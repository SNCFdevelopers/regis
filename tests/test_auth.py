import json
import logging
import os
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from regis.adapters.driven.registry.client import RegistryClient
from regis.adapters.driving.cli.cli import main


def _challenge(header: str, registry: str = "harbor.example") -> MagicMock:
    """Drive one 401 → token → 200 round trip; return the mocked session."""
    with patch("regis.adapters.driven.registry.client.requests.Session") as session_cls:
        session = session_cls.return_value
        resp_401 = MagicMock(status_code=401)
        resp_401.headers = {"WWW-Authenticate": header}
        resp_200 = MagicMock(status_code=200)
        resp_200.json.return_value = {}
        session.request.side_effect = [resp_401, resp_200]
        session.get.return_value.json.return_value = {"token": "t"}
        RegistryClient(registry, "o/r", username="u", password="p").list_tags()
    return session


def _token_request(realm: str):
    """Return the token request issued after a Bearer challenge naming *realm*."""
    return _challenge(f'Bearer realm="{realm}",service="s"').get.call_args


class TestRegistryAuth:
    """Test registry authentication logic."""

    @patch("regis.adapters.driven.registry.auth.Path.home")
    def test_resolve_credentials_aliases(self, mock_home):
        """Test resolve_credentials handles Docker Hub aliases."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        # Test CLI override with alias
        user, pwd = resolve_credentials(
            "registry-1.docker.io", cli_auths=["docker.io=alias_user:alias_pass"]
        )
        assert user == "alias_user"
        assert pwd == "alias_pass"

        # Test Env Var with alias
        env = {
            "REGIS_AUTH_DOCKER_IO_USERNAME": "env_alias_user",
            "REGIS_AUTH_DOCKER_IO_PASSWORD": "env_alias_pass",
        }
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("registry-1.docker.io")
            assert user == "env_alias_user"
            assert pwd == "env_alias_pass"

    def test_client_init_with_credentials(self):
        """Test RegistryClient initialization with credentials."""
        client = RegistryClient(
            "registry.example.com",
            "library/nginx",
            username="user",
            password="password",
        )
        assert client.username == "user"
        assert client.password == "password"

    @patch("regis.adapters.driven.registry.client.requests.Session")
    def test_client_authentication_token_request(self, mock_session_cls):
        """Test that credentials are sent during token authentication."""
        mock_session = mock_session_cls.return_value

        # Mock 401 response for the initial request
        resp_401 = MagicMock()
        resp_401.status_code = 401

        # The WWW-Authenticate header that triggers auth
        resp_401.headers = {
            "WWW-Authenticate": 'Bearer realm="https://auth.docker.io/token",service="registry.docker.io",scope="repository:library/nginx:pull"'
        }

        # Mock 200 response for the token request
        token_resp = MagicMock()
        token_resp.status_code = 200
        token_resp.json.return_value = {"token": "fake-token"}

        # Mock 200 response for the retried request
        resp_200 = MagicMock()
        resp_200.status_code = 200
        resp_200.json.return_value = {}

        # Configure side_effects for session.get
        # 1. Initial request -> 401
        # 2. Token request -> 200
        # 3. Retried request -> 200
        mock_session.request.side_effect = [resp_401, resp_200]
        mock_session.get.return_value = token_resp

        client = RegistryClient(
            "registry.example.com",
            "library/nginx",
            username="myuser",
            password="mypassword",
        )

        # Trigger a request that requires auth
        client.list_tags()

        # Verify calls
        assert mock_session.request.call_count == 2
        assert mock_session.get.call_count == 1

        # Check the token request (only 1 call to get)
        token_call = mock_session.get.call_args_list[0]
        args, kwargs = token_call

        assert args[0] == "https://auth.docker.io/token"
        assert kwargs["auth"] == ("myuser", "mypassword")

    @patch("regis.utils.report.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    @patch("regis.adapters.driving.cli.commands.analyze.RegistryClient")
    def test_cli_passes_credentials(
        self, mock_client_cls, mock_discover, mock_validate
    ):
        """Test that CLI passes credentials from env vars."""
        runner = CliRunner()

        # Mock an analyzer setup
        mock_analyzer_cls = MagicMock()
        mock_analyzer_instance = mock_analyzer_cls.return_value
        mock_analyzer_instance.analyze.return_value = {"some": "data"}
        mock_discover.return_value = {"test_analyzer": mock_analyzer_cls}
        mock_client_cls.return_value.get_digest.return_value = None

        env = {
            "REGIS_USERNAME": "env_user",
            "REGIS_PASSWORD": "env_password",
            "REGIS_REGISTRY": "docker.io",
        }

        with patch.dict(os.environ, env):
            result = runner.invoke(main, ["analyze", "nginx", "-a", "test_analyzer"])

        assert result.exit_code == 0

        # RegistryClient is called once for the digest fetch and once per
        # analyzer thread — verify all calls use the env credentials.
        assert mock_client_cls.call_count >= 1
        for call in mock_client_cls.call_args_list:
            _, kwargs = call
            assert kwargs["username"] == "env_user"
            assert kwargs["password"] == "env_password"

    @patch("regis.adapters.driven.registry.auth.Path.home")
    def test_resolve_credentials_precedence(self, mock_home):
        """Test resolve_credentials precedence: CLI > Domain Env > Global Env > config.json."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        # 1. Test CLI overrides
        user, pwd = resolve_credentials(
            "registry.example.com", cli_auths=["registry.example.com=cli_user:cli_pass"]
        )
        assert user == "cli_user"
        assert pwd == "cli_pass"

        # 2. Test Domain-specific Env Vars
        env = {
            "REGIS_AUTH_REGISTRY_EXAMPLE_COM_USERNAME": "domain_user",
            "REGIS_AUTH_REGISTRY_EXAMPLE_COM_PASSWORD": "domain_pass",
            "REGIS_USERNAME": "global_user",
            "REGIS_PASSWORD": "global_pass",
        }
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("registry.example.com")
            assert user == "domain_user"
            assert pwd == "domain_pass"

        # 3. Test Global Env Vars (scoped to the registries named in REGIS_REGISTRY)
        env = {
            "REGIS_USERNAME": "global_user",
            "REGIS_PASSWORD": "global_pass",
            "REGIS_REGISTRY": "registry.example.com",
        }
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("registry.example.com")
            assert user == "global_user"
            assert pwd == "global_pass"

        # 4. Test Docker config.json
        mock_path = MagicMock()
        mock_home.return_value = mock_path
        docker_path = MagicMock()
        (mock_path / ".docker" / "config.json").return_value = docker_path
        docker_path.exists.return_value = True

        mock_config = {
            "auths": {
                "registry.example.com": {
                    "auth": "ZG9ja2VyX3VzZXI6ZG9ja2VyX3Bhc3M="  # docker_user:docker_pass
                }
            }
        }
        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "regis.adapters.driven.registry.auth.open", new_callable=MagicMock
            ) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = ""
                with patch("json.load", return_value=mock_config):
                    user, pwd = resolve_credentials("registry.example.com")
                    assert user == "docker_user"
                    assert pwd == "docker_pass"

    @patch("regis.utils.report.validate_report")
    @patch("regis.adapters.driving.cli.commands.analyze._discover_analyzers")
    @patch("regis.adapters.driving.cli.commands.analyze.RegistryClient")
    def test_cli_passes_cli_auth_override(
        self, mock_client_cls, mock_discover, mock_validate
    ):
        """Test that CLI passes --auth overrides."""
        runner = CliRunner()

        # Mock an analyzer setup
        mock_analyzer_cls = MagicMock()
        mock_analyzer_instance = mock_analyzer_cls.return_value
        mock_analyzer_instance.analyze.return_value = {"some": "data"}
        mock_discover.return_value = {"test_analyzer": mock_analyzer_cls}
        mock_client_cls.return_value.get_digest.return_value = None

        result = runner.invoke(
            main,
            [
                "analyze",
                "registry.example.com/library/nginx",
                "-a",
                "test_analyzer",
                "--auth",
                "registry.example.com=override_user:override_pass",
            ],
        )

        assert result.exit_code == 0

        # RegistryClient is called once for the digest fetch and once per
        # analyzer thread — verify all calls use the overridden credentials.
        assert mock_client_cls.call_count >= 1
        for call in mock_client_cls.call_args_list:
            _, kwargs = call
            assert kwargs["username"] == "override_user"
            assert kwargs["password"] == "override_pass"

    def test_global_env_only_for_designated_registries(self):
        """REGIS_USERNAME/REGIS_PASSWORD go only to the hosts listed in REGIS_REGISTRY."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        env = {
            "REGIS_USERNAME": "global_user",
            "REGIS_PASSWORD": "global_pass",
            "REGIS_REGISTRY": "harbor.example, docker.io",
        }
        with patch.dict(os.environ, env, clear=True):
            assert resolve_credentials("harbor.example") == (
                "global_user",
                "global_pass",
            )
            # Docker Hub aliases resolve to the listed name.
            assert resolve_credentials("registry-1.docker.io") == (
                "global_user",
                "global_pass",
            )
            # A registry taken from an untrusted image reference gets nothing.
            assert resolve_credentials("evil.example") == (None, None)

    def test_global_env_ignored_without_registry_scope(self, caplog):
        """Without REGIS_REGISTRY the global pair is never sent, and the operator is told."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        env = {"REGIS_USERNAME": "global_user", "REGIS_PASSWORD": "global_pass"}
        with patch.dict(os.environ, env, clear=True), caplog.at_level(logging.WARNING):
            assert resolve_credentials("harbor.example") == (None, None)
        assert "REGIS_REGISTRY" in caplog.text

    def test_basic_auth_sent_to_https_realm(self):
        """Credentials reach the token endpoint when the realm is https."""
        call = _token_request("https://harbor.example/service/token")
        assert call.args[0] == "https://harbor.example/service/token"
        assert call.kwargs["auth"] == ("u", "p")

    def test_basic_auth_refused_for_http_realm(self, caplog):
        """A plaintext realm never receives Basic auth, whatever the credential source."""
        with caplog.at_level(logging.WARNING):
            call = _token_request("http://harbor.example/service/token")
        assert call.kwargs["auth"] is None
        assert "https" in caplog.text

    def test_domain_env_vars_do_not_collide_across_hostnames(self):
        """`-` and `:` get their own encoding, so a look-alike host resolves nothing."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        env = {
            "REGIS_AUTH_HARBOR_CORP_IO_USERNAME": "dot_user",
            "REGIS_AUTH_HARBOR_CORP_IO_PASSWORD": "dot_pass",
            "REGIS_AUTH_HARBOR__CORP_IO_USERNAME": "dash_user",
            "REGIS_AUTH_HARBOR__CORP_IO_PASSWORD": "dash_pass",
            "REGIS_AUTH_LOCALHOST___5000_USERNAME": "port_user",
            "REGIS_AUTH_LOCALHOST___5000_PASSWORD": "port_pass",
        }
        with patch.dict(os.environ, env, clear=True):
            assert resolve_credentials("harbor.corp.io") == ("dot_user", "dot_pass")
            assert resolve_credentials("harbor-corp.io") == ("dash_user", "dash_pass")
            assert resolve_credentials("localhost:5000") == ("port_user", "port_pass")
        # Only the dotted host is configured: the attacker-registrable
        # look-alike must not inherit its credentials.
        with patch.dict(os.environ, dict(list(env.items())[:2]), clear=True):
            assert resolve_credentials("harbor-corp.io") == (None, None)

    def test_basic_challenge_never_sends_credentials(self):
        """No Bearer realm → no token request at all, not a Docker Hub fallback."""
        from regis.adapters.driven.registry.client import RegistryError

        with pytest.raises(RegistryError, match="Bearer realm"):
            _challenge('Basic realm="Registry Realm"')

    def test_docker_hub_challenge_without_realm_uses_hub_endpoint(self):
        """Docker Hub keeps its historical default realm."""
        session = _challenge("", registry="registry-1.docker.io")
        call = session.get.call_args
        assert call.args[0] == "https://auth.docker.io/token"
        assert call.kwargs["auth"] == ("u", "p")

    def test_resolve_credentials_from_docker_auth_config_env(self):
        """Test resolve_credentials from DOCKER_AUTH_CONFIG env var."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        auth_config = {
            "auths": {
                "registry.example.com": {
                    "auth": "ZW52X2NvbmZpZ191c2VyOmVudl9jb25maWdfcGFzcw=="  # env_config_user:env_config_pass
                }
            }
        }
        env = {"DOCKER_AUTH_CONFIG": json.dumps(auth_config)}
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("registry.example.com")
            assert user == "env_config_user"
            assert pwd == "env_config_pass"

    def test_resolve_credentials_from_docker_hub_env(self):
        """Test resolve_credentials from DOCKER_HUB_* and DOCKER_* env vars."""
        from regis.adapters.driven.registry.auth import resolve_credentials

        # Test DOCKER_HUB_*
        env = {
            "DOCKER_HUB_USERNAME": "hub_user",
            "DOCKER_HUB_PASSWORD": "hub_password",
        }
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("docker.io")
            assert user == "hub_user"
            assert pwd == "hub_password"

        # Test DOCKER_*
        env = {
            "DOCKER_USERNAME": "docker_user",
            "DOCKER_PASSWORD": "docker_password",
        }
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("registry-1.docker.io")
            assert user == "docker_user"
            assert pwd == "docker_password"

        # Verify not used for other registries
        with patch.dict(os.environ, env, clear=True):
            user, pwd = resolve_credentials("ghcr.io")
            assert user is None
            assert pwd is None

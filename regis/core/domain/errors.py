"""Core exception hierarchy for regis.

All errors raised inside the hexagonal core (domain, application) and by the
driven adapters derive from :class:`RegisError`. Only the driving CLI adapter
translates these into ``click.ClickException`` at the process boundary — the
core never imports ``click``.
"""


class RegisError(Exception):
    """Base class for all regis errors."""


class AnalyzerError(RegisError):
    """Raised when an analyzer encounters an error."""


class RegistryError(RegisError):
    """Raised when the registry adapter fails (HTTP, auth, manifest)."""


class NotFoundError(RegistryError):
    """Raised when the registry answers that a tag, a manifest or a blob does not exist."""


class ToolError(RegisError):
    """Raised when an external tool is missing, fails, times out, or emits bad output."""


class ReportError(RegisError):
    """Raised when report emission fails."""


class PlaybookError(RegisError):
    """Raised when a playbook cannot be loaded, validated, or evaluated."""


class UntrustedPlaybookError(PlaybookError):
    """Raised when a playbook from a registry carries no signature from a trusted signer."""


# Maps a caught exception to the "type" of an error stub and of a span.
_ERROR_KIND: tuple[tuple[type[BaseException], str], ...] = (
    (RegistryError, "registry"),
    (AnalyzerError, "analysis"),
    (ToolError, "tool"),
)


def error_kind(exc: BaseException) -> str:
    """Return the kind of *exc*: registry, analysis, tool or unexpected."""
    for exc_type, kind in _ERROR_KIND:
        if isinstance(exc, exc_type):
            return kind
    return "unexpected"

"""Write the LikeC4 views into the arc42 sections, as Mermaid blocks GitHub renders.

A section asks for a view with a pair of markers; what lies between them is generated:

    <!-- likec4:context -->
    <!-- /likec4:context -->

Usage: python3 docs/architecture/embed_views.py [--check]
--check changes nothing and exits 1 when a section is out of step with the model.
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NPM = shutil.which("npm") or "npm"
MARKERS = re.compile(r"(<!-- likec4:([\w-]+) -->\n).*?(<!-- /likec4:\2 -->)", re.DOTALL)


def export_views() -> dict[str, str]:
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(  # noqa: S603 -- fixed argv
            [
                NPM,
                "exec",
                "--prefix",
                str(HERE),
                "--",
                "likec4",
                "gen",
                "mmd",
                "-o",
                out,
                str(HERE / "model"),
            ],
            check=True,
            capture_output=True,
        )
        return {f.stem: f.read_text() for f in Path(out).glob("*.mmd")}


def embed(text: str, views: dict[str, str], where: Path) -> str:
    def block(m: re.Match[str]) -> str:
        name = m.group(2)
        if name not in views:
            sys.exit(f"{where}: no LikeC4 view named {name!r}")
        return f"{m.group(1)}```mermaid\n{views[name].strip()}\n```\n{m.group(3)}"

    return MARKERS.sub(block, text)


def main() -> int:
    check = "--check" in sys.argv[1:]
    views = export_views()
    stale = []
    for section in sorted((HERE / "arc42").glob("*.md")):
        text = section.read_text()
        new = embed(text, views, section)
        if new != text:
            stale.append(section)
            if not check:
                section.write_text(new)
    if check and stale:
        for section in stale:
            print(
                f"{section.relative_to(HERE.parent.parent)}: out of step with the model;"
                " run make views"
            )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

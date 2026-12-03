"""Version README image URLs by content so updated SVGs get a new cache key."""
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
IMAGE = re.compile(
    r'(\b(?:src|srcset)=")(\./garden/(?:hello|garden)_(?:light|dark)\.svg)'
    r'(?:\?[^"]*)?(")'
)


def refresh(readme: str, root: Path) -> str:
    def replace(match: re.Match) -> str:
        digest = hashlib.sha256((root / match[2]).read_bytes()).hexdigest()[:16]
        return f"{match[1]}{match[2]}?v={digest}{match[3]}"

    return IMAGE.sub(replace, readme)


def main() -> None:
    path = ROOT / "README.md"
    before = path.read_text()
    after = refresh(before, ROOT)
    if after != before:
        path.write_text(after)
        print("Updated README image versions.")
    else:
        print("README image versions are already current.")


if __name__ == "__main__":
    main()

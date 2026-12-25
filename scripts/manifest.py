"""Write MANIFEST.sha256 for the data, exhibits, paper, scripts and tests, or check it with --check. Also works with: shasum -a 256 -c"""
import hashlib
import sys

from common import ROOT


def text():
    paths = sorted(p for d in ("data", "exhibits", "paper", "scripts", "tests") for p in (ROOT / d).glob("*.*") if p.is_file() and not p.name.startswith("."))
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n" for p in paths)


if __name__ == "__main__":
    target = ROOT / "MANIFEST.sha256"
    if "--check" in sys.argv:
        ok = target.exists() and target.read_text() == text()
        print("manifest: matches" if ok else "manifest: files changed since it was written")
        sys.exit(0 if ok else 1)
    target.write_text(text())
    print("manifest: root", hashlib.sha256(text().encode()).hexdigest())

"""Optional, needs network. Download the source documents and check each SHA-256.

Files go to raw/ (not in Git, about 45 MB). Only extract_evidence.py and render_exhibits.py need them.
"""
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import ROOT, load

RAW = ROOT / "raw"


def matches(path, src):
    return path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == src["sha256"]


def fetch(src):
    """Return (line to print, whether it is a failure). The server sometimes cuts a file short without an error, so a bad hash is tried again."""
    name = src["source_id"]
    path = RAW / f"{name}.{src['format']}"
    part = path.with_suffix(".part")
    if matches(path, src):
        return f"OK       {name}", False
    if src["format"] == "html" and path.exists():
        return f"NOTE     {name} page bytes changed (visitor counter); quotes are checked instead", False
    for _ in range(3):
        done = subprocess.run(["curl", "-fsSL", "--max-time", "900", "-A", "Mozilla/5.0", "-o", str(part), src["url"].replace(" ", "%20")])
        if done.returncode == 0 and (src["format"] == "html" or matches(part, src)):
            part.replace(path)
            return fetch(src)
    part.unlink(missing_ok=True)
    if done.returncode:
        return f"FAILED   {name} curl exit {done.returncode}", True
    return f"CHANGED  {name} is not the file these quotes were taken from, so it was not kept", True


def main():
    RAW.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(fetch, load("sources")))
    print("\n".join(line for line, _ in results))
    return int(any(bad for _, bad in results))


if __name__ == "__main__":
    sys.exit(main())

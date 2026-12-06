"""Puts a pinned copy of brick-ui into an app, or checks the copy an app has.

    python tools/sync.py <app folder> [--into brick_ui] [--check] [--force]

The copy goes in <app>/<into> (default brick_ui, beside the app's main.py; or vendor/brick_ui if vendor/ is on the
app's path). With it goes VENDORED.json: the version, the brick-ui commit, the date, and a
sha256 of every file, so anyone can see which brick-ui an app runs and whether its copy was edited.

- Each app has its own copy, so updating one app never changes another.
- A copy with local edits is not overwritten (fix the edit in brick-ui instead); --force overwrites anyway.
- Files brick-ui no longer has are removed from the copy, but only ones the last sync put there.
- --check only checks: exit 0 when the copy matches its stamp, 1 when it was edited or is missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "brick_ui"
STAMP = "VENDORED.json"


BINARY = (".so", ".dll")  # the native core's libraries: copied byte for byte
NATIVE = ("*.c",) + tuple("*" + ext for ext in BINARY)  # in native/: its source and libraries go too


def source_files(source: Path = SOURCE) -> dict[str, bytes]:
    """The package's files to copy: every .py, and the native core's source and libraries, by path relative to
    the package; LF line endings for text."""
    out = {}
    paths = list(source.rglob("*.py")) + [p for pat in NATIVE for p in (source / "native").glob(pat)]
    for path in sorted(paths):
        if "__pycache__" in path.parts:
            continue
        out[path.relative_to(source).as_posix()] = as_copied(path.name, path.read_bytes())
    return out


def as_copied(name: str, data: bytes) -> bytes:
    """A file's bytes as copied and stamped: LF line endings for text, binaries as they are."""
    return data if name.endswith(BINARY) else lf(data)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def version_of(files: dict[str, bytes]) -> str:
    for line in files["__init__.py"].decode().splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip("\"'")
    return "?"


def commit(repo: Path = REPO) -> str:
    """The brick-ui commit, with "-dirty" when the package has changes not committed."""
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True,
                              check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "brick_ui"], cwd=repo, capture_output=True,
                               text=True, check=True).stdout.strip()
        return head + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def safe_name(dest: Path, name: str) -> bool:
    """A file name from a stamp that stays inside the copy."""
    if not isinstance(name, str) or not name or name.startswith(("/", "\\")) or ".." in Path(name).parts:
        return False
    return dest.resolve() in (dest / name).resolve().parents


def read_stamp(dest: Path) -> dict | None:
    try:
        stamp = json.loads((dest / STAMP).read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(stamp, dict) or not isinstance(stamp.get("files", {}), dict):
        return None
    return stamp


def edits(dest: Path) -> list[str]:
    """What differs in a copy from its stamp: files changed, gone, or added. Empty when it matches."""
    stamp = read_stamp(dest)
    if stamp is None:
        return ["no %s" % STAMP]
    out = []
    for name, digest in stamp.get("files", {}).items():
        if not safe_name(dest, name):
            out.append("bad name in stamp: %r" % name)
            continue
        path = dest / name
        if not path.is_file():
            out.append("gone: " + name)
        elif sha(as_copied(name, path.read_bytes())) != digest:  # a CRLF checkout of the copy is not an edit
            out.append("changed: " + name)
    for path in sorted(dest.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        name = path.relative_to(dest).as_posix()
        if name not in stamp.get("files", {}):
            out.append("added: " + name)
    return out


def sync(app: Path, into: str = "brick_ui", force: bool = False, source: Path = SOURCE,
         repo: Path = REPO) -> dict:
    """Copies the package into app/into and writes its stamp. Returns the stamp. Raises SystemExit when the copy
    there has local edits and force is not given."""
    app = app.resolve()
    dest = (app / into).resolve()
    if app not in dest.parents:
        raise SystemExit("--into must be a folder inside the app: %s" % into)
    if dest.exists():
        stamp = read_stamp(dest)
        if stamp is None and any(dest.iterdir()):
            raise SystemExit("%s is there but is not a brick-ui copy (no %s, or a broken one). Move it out of the "
                             "way first." % (dest, STAMP))
        found = edits(dest) if stamp is not None else []
        if found and not force:
            raise SystemExit("The copy in %s was edited:\n  %s\nMake the change in brick-ui instead, or use "
                             "--force to overwrite it." % (dest, "\n  ".join(found)))
        old = (stamp or {}).get("files", {})
    else:
        old = {}
    files = source_files(source)
    for name in old:
        if name not in files and safe_name(dest, name):
            (dest / name).unlink(missing_ok=True)
    for name, data in files.items():
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    stamp = {
        "package": "brick_ui",
        "version": version_of(files),
        "commit": commit(repo),
        "synced": time.strftime("%Y-%m-%d"),
        "from": "https://github.com/Clinteastman/brick-ui",
        "files": {name: sha(data) for name, data in files.items()},
    }
    (dest / STAMP).write_text(json.dumps(stamp, indent=2) + "\n", newline="\n")
    return stamp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("app", type=Path, help="the app's folder")
    ap.add_argument("--into", default="brick_ui", help="where in the app the copy goes (default brick_ui)")
    ap.add_argument("--check", action="store_true", help="only check the copy against its stamp")
    ap.add_argument("--force", action="store_true", help="overwrite a copy with local edits")
    opts = ap.parse_args(argv)
    dest = opts.app / opts.into
    if opts.check:
        stamp = read_stamp(dest)
        found = edits(dest)
        if found:
            print("%s: does not match its stamp:\n  %s" % (dest, "\n  ".join(found)))
            return 1
        print("%s: brick-ui %s (%s), as synced on %s" % (dest, stamp["version"], stamp["commit"][:12],
                                                          stamp["synced"]))
        return 0
    stamp = sync(opts.app, opts.into, opts.force)
    print("%s: brick-ui %s (%s), %d files" % (dest, stamp["version"], stamp["commit"][:12], len(stamp["files"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())

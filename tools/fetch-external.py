#!/usr/bin/env python3
"""Fetch the open test corpora that Nodalia's apps are checked against, at pinned commits.

`external/SOURCES.toml` lists each source: its repository, the commit, the folders used, its
licence, the apps that use it and the SHA-256 digest of those folders. Nothing from these
repositories is copied into nodalia-corpus: this tool clones them (sparsely, without history) into
a folder you name, then checks the digest, so a moved tag or a changed file is caught.

    tools/fetch-external.py --list
    tools/fetch-external.py DEST NAME [NAME ...]      # or `all`
    tools/fetch-external.py DEST NAME --digest-only   # print the digest of a folder already there

Digest: the files in the listed folders, sorted by path, as `<sha256>  <path>\\n` lines; the
digest is the SHA-256 of that text.

Downloaded files are untrusted data. Keep DEST away from anything you run, and open the files
with the app under test, never by running code that came with them.
"""
import hashlib
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parent / "external" / "SOURCES.toml"


def digest(root: Path, paths: list[str]) -> tuple[str, int]:
    files = []
    for p in paths:
        base = root / p
        if base.is_file():
            files.append(base)
        else:
            files.extend(
                f for f in base.rglob("*")
                if f.is_file() and not f.is_symlink() and ".git" not in f.relative_to(root).parts
            )
    lines = []
    for f in sorted(files, key=lambda f: f.relative_to(root).as_posix().encode()):
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        lines.append(f"{h}  {f.relative_to(root).as_posix()}\n")
    return hashlib.sha256("".join(lines).encode()).hexdigest(), len(lines)


def git(*args: str, cwd: Path | None = None) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True)


def fetch(name: str, src: dict, dest: Path) -> Path:
    target = dest / name
    if not target.exists():
        git("init", "-q", str(target))
        git("remote", "add", "origin", src["repo"], cwd=target)
        if src["paths"] != ["."]:
            git("config", "core.sparseCheckout", "true", cwd=target)
            (target / ".git" / "info").mkdir(exist_ok=True)
            (target / ".git" / "info" / "sparse-checkout").write_text("".join(f"/{p.rstrip('/')}/\n" if not Path(p).suffix else f"/{p}\n" for p in src["paths"]))
        git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", src["commit"], cwd=target)
        git("checkout", "-q", "FETCH_HEAD", cwd=target)
    return target


def main() -> int:
    args = sys.argv[1:]
    sources = tomllib.loads(SOURCES.read_text())["source"]
    if args == ["--list"] or not args:
        for n, s in sources.items():
            print(f"{n:14} {s['commit'][:10]}  {s['licence']:28} {', '.join(s['apps'])}")
        return 0
    digest_only = "--digest-only" in args
    args = [a for a in args if a != "--digest-only"]
    dest, names = Path(args[0]), args[1:]
    names = list(sources) if names == ["all"] else names
    bad = 0
    for n in names:
        s = sources.get(n)
        if s is None:
            print(f"unknown source {n}", file=sys.stderr)
            return 2
        root = dest / n if digest_only else fetch(n, s, dest)
        got, count = digest(root, s["paths"])
        ok = got == s["sha256"]
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {n}: {count} files, {got}" + ("" if ok else f" (expected {s['sha256']})"))
        if ok and not digest_only:
            print(f"    {root}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

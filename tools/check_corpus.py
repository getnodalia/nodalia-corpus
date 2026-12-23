"""Offline checks for Forja drawings and external corpus metadata. Python 3.11+."""
import hashlib
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
LINE = re.compile(r"([0-9a-f]{64})  ([a-zA-Z0-9][a-zA-Z0-9._-]*\.dxf)")


def drawings(folder):
    expected = {}
    for number, line in enumerate((folder / "SHA256SUMS").read_text(encoding="utf-8").splitlines(), 1):
        match = LINE.fullmatch(line)
        if not match or match[2] in expected:
            raise ValueError(f"SHA256SUMS:{number}: invalid or duplicate entry")
        expected[match[2]] = match[1]
    actual = {p.name for p in folder.iterdir() if p.suffix.lower() == ".dxf"}
    if not expected or actual != expected.keys():
        raise ValueError(f"DXF inventory mismatch: {sorted(actual ^ expected.keys())}")
    for name, digest in expected.items():
        path = folder / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{name}: expected a regular file")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"{name}: checksum mismatch")
    return len(expected)


def string_list(value):
    return (isinstance(value, list) and bool(value)
            and all(isinstance(item, str) and item.strip() for item in value)
            and len(set(value)) == len(value))


def relative(path):
    if path == ".":
        return True
    return "\\" not in path and not any(part in ("", ".", "..") for part in path.split("/"))


def external(sources):
    if not isinstance(sources, dict) or not sources:
        raise ValueError("missing external sources")
    for name, src in sources.items():
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", name) or not isinstance(src, dict):
            raise ValueError(f"invalid source: {name}")
        for key in ("repo", "licence", "commit", "sha256"):
            if not isinstance(src.get(key), str) or not src[key].strip():
                raise ValueError(f"{name}: missing {key}")
        for key, size in (("commit", 40), ("sha256", 64)):
            if len(src[key]) != size or not re.fullmatch("[0-9a-f]+", src[key]):
                raise ValueError(f"{name}: invalid {key}")
        if not string_list(src.get("apps")):
            raise ValueError(f"{name}: expected app names")
        if not string_list(src.get("paths")) or not all(map(relative, src["paths"])):
            raise ValueError(f"{name}: expected relative paths")
        if type(src.get("files")) is not int or src["files"] < 1:
            raise ValueError(f"{name}: expected positive file count")
    return len(sources)


if __name__ == "__main__":
    try:
        count = drawings(ROOT / "forja")
        with (ROOT / "external/SOURCES.toml").open("rb") as stream:
            manifests = external(tomllib.load(stream).get("source"))
        print(f"Checked {count} local DXF checksums and metadata for {manifests} sources (offline).")
    except (OSError, ValueError) as error:
        sys.exit(str(error))

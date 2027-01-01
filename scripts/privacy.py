"""Reject private profile state before packing a public tree or archive."""

from pathlib import Path
import re
import hashlib
import zipfile
from mac import FILES


LUNAR = "30e66ebc3c7223397f2d98368e159ae6d636571056bbe6885f1fcafad56ad1c9"


def private_name(name):
    if name in ("hare/lua/lunar.db", "lua/lunar.db"):
        return False
    parts = name.lower().replace("\\", "/").split("/")
    return any(
        part.startswith(".")
        or "userdb" in part
        or "custom_phrase" in part
        or "private" in part
        or part
        in {
            "build",
            "sync",
            "backup",
            "backups",
            "user.yaml",
            "installation.yaml",
            "user_local.dict.yaml",
            "cn_en_local.txt",
            "squirrel.custom.yaml",
            "default.custom.yaml",
            "update.py",
            "current",
            "lock",
        }
        or part.endswith(
            (
                ".bin",
                ".gram",
                ".log",
                ".plist",
                ".snapshot",
                ".userdb.txt",
                ".bak",
                ".ldb",
                ".db",
            )
        )
        or "user_local" in part
        or part.endswith("_local.dict.yaml")
        for part in parts
    )


def inspect_public(root):
    allowed = {
        "cn",
        "hare",
        "mac",
        "licenses",
        "comparison.json",
        "state.json",
        "sources.json",
        "performance.json",
        "tests.json",
        "README.md",
        "SOURCES.md",
        "LICENSE",
        "VERSION",
        "vocabulary.tsv",
        "changes.tsv",
        "CHANGELOG.md",
        "recipe.toml",
    }
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if rel.parts[0] not in allowed or private_name(str(rel)) or f.is_symlink():
            raise ValueError("Forbidden release path")
        if f.is_file():
            if (
                f.suffix == ".db"
                and hashlib.sha256(f.read_bytes()).hexdigest() != LUNAR
            ):
                raise ValueError("Unexpected database")
            if rel.parts[0] == "mac" and f.name not in FILES + ["checksums.json"]:
                raise ValueError("Unexpected Mac file")
            if f.name.endswith(".custom.yaml") and str(rel) not in (
                "hare/rime_ice.custom.yaml",
                "hare/t9.custom.yaml",
                "hare/radical_pinyin.custom.yaml",
                "hare/melt_eng.custom.yaml",
            ):
                raise ValueError("Unexpected customization")
            if f.suffix in (".yaml", ".tsv", ".txt", ".json") and re.search(
                rb"(?m)^#@/db_type\s+userdb|^#@/(user_id|rime_version)\s+|/Users/[^/]+/Library/Rime",
                f.read_bytes(),
            ):
                raise ValueError("Unexpected user export")


def check_release(root, dist):
    inspect_public(root)
    for z in dist.glob("*.zip"):
        with zipfile.ZipFile(z) as archive:
            if any(
                private_name(name)
                or (
                    name.endswith(".db")
                    and hashlib.sha256(archive.read(name)).hexdigest() != LUNAR
                )
                for name in archive.namelist()
            ):
                raise ValueError("Unexpected archive contents")
    if not all(
        private_name(n)
        for n in (
            "a/foo.userdb/LOCK",
            "x/installation.yaml",
            "sync/f.txt",
            "mac/custom_phrase.txt",
            "a/b.userdb.txt",
            "a/../test.txt",
            "en_dicts/cn_en_local.txt",
        )
    ):
        raise AssertionError("Privacy checks failed")


if __name__ == "__main__":
    check_release(Path("out"), Path("build/release"))

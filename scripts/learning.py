"""Exercise selection and persistence with synthetic input in fresh, disposable profiles."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from build import num
from runtime import B

IGNORE = shutil.ignore_patterns(
    "*.userdb*", "user.yaml", "installation.yaml", "*.log", "sync", "custom_phrase*.txt"
)


def session(engine, directory, schema, mode, data):
    result = subprocess.run(
        [engine, schema, mode],
        input=data,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        cwd=directory,
        check=True,
        timeout=30,
    )
    return result.stdout.strip().splitlines()


def learning(profile, engine=None, previous=None):
    engine = engine or B / "engine"
    for schema in ("rime_ice", "t9"):
        cfg = (
            (profile / f"build/{schema}.schema.yaml")
            .read_text()
            .split("\ntranslator:\n", 1)[1]
            .split("\n", 30)
        )
        assert "  user_dict: rime_ice" in cfg and "  dictionary: rime_ice" in cfg
    result = {}
    cases = [
        ("rime_ice", "t9", "xiongmaodengta", "熊猫灯塔"),
        ("t9", "rime_ice", "songshuchepiao", "松鼠车票"),
    ]
    for source, target, pinyin, phrase in cases:
        key = lambda schema: num(pinyin) if schema == "t9" else pinyin
        with tempfile.TemporaryDirectory(dir=B) as tmp:
            d = Path(tmp) / "sandbox"
            shutil.copytree(profile, d, ignore=IGNORE, symlinks=True)

            def top(s):
                return session(engine, d, s, "step", key(s) + "\n")[0].split("\t")[1]

            assert top(target) != phrase, "Fixture already first"
            assert (
                session(
                    engine, d, source, "teach", (key(source) + " " + phrase + "\n") * 3
                )
                == ["committed"] * 3
            )
            assert top(target) == phrase and top(source) == phrase
            assert {p.name for p in d.glob("*.userdb")} == {"rime_ice.userdb"}
            # Use a fresh profile as an independent negative control.
            other = Path(tmp) / "empty"
            shutil.copytree(profile, other, ignore=IGNORE, symlinks=True)
            assert (
                session(engine, other, target, "step", key(target) + "\n")[0].split(
                    "\t"
                )[1]
                != phrase
            )
            result[source + "_to_" + target] = True
    if previous:
        with tempfile.TemporaryDirectory(dir=B) as tmp:
            d = Path(tmp) / "upgrade"
            shutil.copytree(previous, d, ignore=IGNORE)
            a, b, k, w = cases[0]
            assert (
                session(engine, d, a, "teach", (k + " " + w + "\n") * 3)
                == ["committed"] * 3
            )
            saved = Path(tmp) / "learned"
            (d / "rime_ice.userdb").rename(saved)
            shutil.rmtree(d)
            shutil.copytree(profile, d, ignore=IGNORE)
            saved.rename(d / "rime_ice.userdb")
            assert session(engine, d, b, "step", num(k) + "\n")[0].split("\t")[1] == w
            result["previous_database"] = True
    return result

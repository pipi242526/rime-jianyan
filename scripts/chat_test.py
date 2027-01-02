"""Independent scenario evaluation, partial input, and second engine verification."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from build import lines, num, py
from probe import stage
from runtime import B, C, H, O, query
from sources import MODEL, pins


def modern(root=B / "modern"):
    archive = C / "rime117.tar.bz2"
    with archive.open("rb") as src:
        assert hashlib.file_digest(src, "sha256").hexdigest() == pins[archive.name][1]
    if root.exists():
        shutil.rmtree(root)
    root.mkdir()
    subprocess.run(["tar", "-xjf", archive, "-C", root], check=True)
    dist = root / "dist"
    lib = dist / "lib"
    plugins = lib / "rime-plugins"
    engine = root / "engine"
    subprocess.run(
        [
            "cc",
            "-I",
            dist / "include",
            "scripts/engine.c",
            lib / "librime.1.dylib",
            plugins / "librime-lua.dylib",
            plugins / "librime-octagram.dylib",
            "-Wl,-rpath," + str(lib),
            "-Wl,-rpath," + str(plugins),
            "-o",
            engine,
        ],
        check=True,
    )

    def compile_profile(d):
        (d / "build").mkdir()
        with (B / (d.name + ".deploy.log")).open("w") as log:
            subprocess.run(
                [dist / "bin/rime_deployer", "--build", ".", ".", "build"],
                cwd=d,
                env=dict(os.environ, DYLD_LIBRARY_PATH=str(lib)),
                stderr=log,
                stdout=log,
                check=True,
            )

    return engine, compile_profile


def samples(t9):
    cases = {"initial": t9["initials"][len(t9["short"]) :]}
    shortcuts = {w for w, k in t9["short"]}
    cases["initial_only"] = [
        pair for pair in cases["initial"] if pair[0] not in shortcuts
    ]
    readings = {
        (w, num(p)): p.split()
        for f in sorted((O / "cn").glob("ninan_*.dict.yaml"))
        if "delta" not in f.name
        for w, p, _ in lines(f)
    }
    for n in (1, 2):
        cases[f"digit{n}"] = [(w, k[:-n]) for w, k in t9["chat"] if len(k) > n]
        cases[f"syllable{n}"] = [
            (w, num("".join(readings[w, k][:-n])))
            for w, k in t9["chat"]
            if len(readings[w, k]) >= 4 + n
        ]
    cases["tone"] = [
        (w, num("".join(a[0] for a in p.split()))) for w, _, p in lines("data/chat.tsv")
    ]
    # Scenarios are never read by the dictionary builder.
    scenes = []
    for row in Path("tests/scenes.txt").read_text().splitlines():
        if not row or row.startswith("#"):
            continue
        label, *words = row.split()
        cases[label] = [(w, num(py(w))) for w in words]
        scenes.extend(words)
    assert len(set(scenes)) == len(scenes) >= 100
    cases["scenes"] = [(w, num(py(w))) for w in scenes]
    cases["scenes_initial"] = [
        (w, num("".join(a[0] for a in py(w).split()))) for w in scenes
    ]
    cases["scenes_partial"] = [(w, k[:-1]) for w, k in cases["scenes"]]
    cases["ambiguity"] = [
        (w, num(py(w)))
        for w in "今天下午有空吗 今天下雨了吗 明天下午下雨吗 今天下午有点事 今天有点事 你今天有空吗 你去那边看看 我今天晚上有点事 我今天没有时间 你那边下雨了吗 我这里有电视 我想问一下可以吗".split()
    ]
    return cases


def evaluate(t9, stats):
    cases = samples(t9)
    codes = json.loads((B / "chat.json").read_text())
    alts = json.loads((B / "alternates.json").read_text())
    assert all(k in codes and codes[k][0] != w for k, w in alts.items())
    assert len(codes) + len(alts) == len(list(lines(H / "jy_chat.dict.yaml")))
    assert all(len(k) >= 5 and set(k) <= set("23456789") for k in codes)
    answers = {}

    def test(d, g, engine=None):
        log = B / (d.name + ".t9.log")
        log.unlink(missing_ok=True)
        keys = [k for group in g.values() for w, k in group]
        r = query(d, "t9", keys, engine=engine)
        if engine:
            assert "librime 1.17.0" in log.read_text()
        if "lts" in d.name:
            assert "loading gram db:" in log.read_text()
        answers[d.name] = r
        scores = stats(g, r)
        print(d.name, scores, flush=True)
        return scores

    result = {"current": test(B / "phone", cases)}
    if (C / "previous/hare").is_dir():
        result["previous"] = test(B / "previous", cases)
        a, b = answers["previous"], answers["phone"]
        result["lost_first"] = {
            name: sum(w in a[k][:1] and w not in b[k][:1] for w, k in group)
            for name, group in cases.items()
        }
        assert result["lost_first"]["initial_only"] <= 2
    ok = [(w, k) for w, k in cases["initial_only"] if w in answers["phone"][k][:1]]
    result["keystrokes"] = {
        "matched": len(ok),
        "initial": sum(len(k) for w, k in ok),
        "pinyin": sum(len(num(py(w))) for w, k in ok),
    }
    engine, compile_profile = modern()
    groups = cases | {
        k: t9[k] for k in ("short", "common", "chat", "holdout", "stress", "frequent")
    }
    skipped_path = C / "skipped_models.json"
    skipped = (
        set(json.loads(skipped_path.read_text())) if skipped_path.exists() else set()
    )
    for name in ("bare117", "lts117"):
        if name == "lts117" and MODEL in skipped:
            result[name] = {"skipped": "upstream_model_drift"}
            result[name + "_step"] = {"skipped": "upstream_model_drift"}
            continue
        d = stage(name, grammar=name == "lts117", deployer=compile_profile)
        schema = (d / "build/t9.schema.yaml").read_text()
        assert "max_homophones: 3" in schema
        scores = test(d, groups, engine)
        assert scores["short"][1] == len(t9["short"]) and scores["common"][2] >= 458
        result[name] = scores
        g = {k: groups[k] for k in ("scenes", "initial", "tone")}
        stepped = stats(
            g,
            query(d, "t9", [k for v in g.values() for _, k in v], True, engine=engine),
        )
        print("step", name, stepped, flush=True)
        assert (
            stepped["initial"][1] >= 0.43 * stepped["initial"][0]
            and stepped["tone"][1] >= 30
        )
        result[name + "_step"] = stepped
    for label in ("current", "bare117", "lts117"):
        if "skipped" in result[label]:
            continue
        for group, minimum in {"initial": 0.43, "digit1": 0.85, "digit2": 0.74}.items():
            n, first, _ = result[label][group]
            assert n and first >= minimum * n, (label, group, first, n)
    return result

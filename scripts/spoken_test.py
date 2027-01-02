import experience

"""Hare Chat controls. Use only public samples, isolated databases and aggregate results."""

import itertools
import json
import subprocess
import shutil
import tempfile
from learning import IGNORE
from pathlib import Path
from build import lines, num, py
from chat_test import modern, samples
from probe import stage
from runtime import B, C, H, deploy, query, write
from sources import HARE_MODEL
from test import batches, stats


def reading(w):
    # Context-dependent Mandarin readings in the evaluation text.
    for a, b in (
        ("多长时间", "duochangshijian"),
        ("我得先", "wodeixian"),
        ("落在车上", "lazaicheshang"),
        ("还给他", "huangeita"),
        ("我得再", "wodeizai"),
    ):
        if a in w:
            left, right = w.split(a, 1)
            return reading(left) + b + reading(right)
    return py(w).replace(" ", "") if w else ""


def phrases():
    cases = {}
    for row in Path("tests/spoken.txt").read_text().splitlines():
        label, *words = row.split()
        cases[label] = words
    for row in Path("tests/phrases.txt").read_text().splitlines():
        if not row or row.startswith("#"):
            continue
        label, left, right = row.split("|")
        cases.setdefault(label, []).extend(
            a + b for a in left.split() for b in right.split()
        )
    assert list(map(len, cases.values())) == [300, 150, 150, 150, 150]
    cases["unseen"] = [
        w
        for row in Path("tests/unseen.txt").read_text().splitlines()
        for w in row.split()[1:]
    ]
    cases["daily"] = Path("tests/holdout.txt").read_text().split()
    cases["scenes"] = [
        w
        for row in Path("tests/scenes.txt").read_text().splitlines()
        if row and not row.startswith("#")
        for w in row.split()[1:]
    ]
    assert (
        len(cases["unseen"]) == 200
        and len(set(itertools.chain.from_iterable(cases.values()))) == 1300
    )
    return cases


def pairs(d, schema, engine, encode):
    data = [
        (a, b)
        for row in Path("tests/segments.txt").read_text().splitlines()
        for a, *parts in [row.split()]
        for b in parts
    ]
    inp = "".join(f"{encode(a)} {a} {encode(b)}\n" for a, b in data)
    p = subprocess.run(
        [engine, schema, "pair"],
        input=inp,
        text=True,
        cwd=d,
        capture_output=True,
        check=True,
    )
    rows = [line.split("\t") for line in p.stdout.splitlines()]
    assert len(rows) == len(data) == 80 and all(
        row[0] == encode(b) for row, (_, b) in zip(rows, data)
    )
    return [
        len(rows),
        sum(b in row[1:2] for row, (_, b) in zip(rows, data)),
        sum(b in row[1:] for row, (_, b) in zip(rows, data)),
    ]


def run():
    skipped_path = C / "skipped_models.json"
    skipped = (
        set(json.loads(skipped_path.read_text())) if skipped_path.exists() else set()
    )
    if HARE_MODEL in skipped:
        raise RuntimeError("紫毫口语未通过来源核验，保留原稳定版")
    engine, compiler = modern(B / "spoken-engine")
    t9, _, mix = batches()
    tests = phrases()
    formal_words = [
        line.strip()
        for line in Path("tests/formal.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    part = samples(t9)
    result = {}
    latency = {}
    previous = {}
    tiny = [
        "".join(k) for n in range(1, 5) for k in itertools.product("23456789", repeat=n)
    ]
    plans = [("current", H, compiler, engine), ("compat", H, deploy, B / "engine")]
    if (C / "previous/hare").exists():
        plans.insert(0, ("previous", C / "previous/hare", compiler, engine))
    for label, source, build, binary in plans:
        d = stage(
            "spoken-" + label,
            grammar=True,
            model_file=HARE_MODEL,
            source=source,
            deployer=build,
        )
        result[label] = {}
        for schema in ["t9", "rime_ice"]:
            nine = schema == "t9"
            cfg = (d / "build" / (schema + ".schema.yaml")).read_text()
            assert "wanxiang-hare" in cfg and "user_dict: rime_ice" in cfg
            assert ("table_translator@jy_chat" in cfg) == nine
            if label != "previous":
                assert f"max_homophones: {3 if nine else 2}" in cfg
                assert (
                    "contextual_suggestions: true" in cfg
                    and "sentence_cutoff_threshold: 0.2" in cfg
                )
                assert (
                    'collocation_penalty: "-24"'
                    if nine
                    else 'collocation_penalty: "-22"'
                ) in cfg

            def encode(w):
                return num(reading(w)) if nine else reading(w)

            g = {k: [(w, encode(w)) for w in v] for k, v in tests.items()}
            g["formal"] = [(w, encode(w)) for w in formal_words]
            g["ambiguity"] = [(w, encode(w)) for w, _ in part["ambiguity"]]
            g["stress"] = [(w, encode(w)) for w, _ in t9["stress"]]
            if nine:
                g.update({k: t9[k] for k in ("common", "short", "frequent", "chat")})
                g.update(
                    {
                        k: part[k]
                        for k in (
                            "initial_only",
                            "tone",
                            "digit1",
                            "digit2",
                            "syllable1",
                            "syllable2",
                        )
                    }
                )
                readings = {
                    w: p
                    for f in sorted((H.parent / "cn").glob("ninan_*.dict.yaml"))
                    if "delta" not in f.name
                    for w, p, _ in lines(f)
                }
                g["initial1000"] = [
                    (w, num("".join(x[0] for x in readings[w].split())))
                    for w, k in t9["chat"][:1000]
                ]
            else:
                g.update(mix)
                g["numbers"] = list(lines("tests/numbers.tsv"))
                g["typos"] = [
                    ("今天", "jintain"),
                    ("明天", "mingtiam"),
                    ("学习", "xuwxi"),
                    ("中国", "zhomgguo"),
                    ("方向", "fangxiag"),
                    ("朋友", "pwngyou"),
                    ("问题", "wwnti"),
                ]
            methods = {}
            if nine:
                methods = {
                    "initial": part["initial_only"],
                    "scenes": part["scenes_initial"],
                    "head": list(experience.hybrid(tests["scenes"], 0, py, num)),
                    "tail": list(experience.hybrid(tests["scenes"], -1, py, num)),
                }
                for method, cases in methods.items():
                    g["method_" + method] = cases
                g["full_control"] = [
                    (w, num(py(w))) for cases in methods.values() for w, _ in cases
                ]
            keys = [k for group in g.values() for w, k in group]
            if nine and label != "compat":
                keys += tiny
            log = B / (d.name + "." + schema + ".log")
            log.unlink(missing_ok=True)
            answers = query(d, schema, keys, engine=binary)
            logs = log.read_text()
            assert "loading gram db:" in logs and "wanxiang-hare" in logs
            assert ("librime 1.16." if label == "compat" else "librime 1.17.") in logs
            summary = stats(g, answers)
            if label != "compat":
                bench = [encode(w) for w in tests["scenes"][::8] + tests["daily"][::12]]
                latency.setdefault(label, {})[schema] = experience.benchmark(
                    d, binary, schema, bench
                )
            if nine:
                summary["effort"] = {
                    mode: experience.evaluate(cases, answers, py, num)
                    for mode, cases in methods.items()
                }
                if label == "current":
                    for mode in ("initial", "scenes", "head", "tail"):
                        if "previous" in result:
                            prev = result["previous"]["t9"]["effort"][mode]
                            assert (
                                summary["effort"][mode]["top"][1] >= prev["top"][1] - 1
                            )
                    for cases in methods.values():
                        step = query(
                            d, schema, [k for w, k in cases], True, engine=binary
                        )
                        assert all(step[k][:3] == answers[k][:3] for w, k in cases)
                    summary["verified"] = experience.ranks(d, binary)
            if label == "previous":
                previous[schema] = answers
            if label == "current" and schema in previous:
                before = previous[schema]
                losses = {
                    m: sum(
                        w in before[k][:1] and w not in answers[k][:1] for w, k in rows
                    )
                    for m, rows in g.items()
                }
                summary["lost_first"] = losses
                if nine:
                    changed = {k for k in tiny if before[k][:1] != answers[k][:1]}
                    reviewed = set(Path("tests/reviewed-short.txt").read_text().split())
                    assert not changed - reviewed, sorted(changed - reviewed)[:10]
                    summary["short_code_changes"] = len(changed)
                    for m in (
                        "common",
                        "short",
                        "frequent",
                        "chat",
                        "initial_only",
                        "digit1",
                        "digit2",
                        "syllable1",
                        "syllable2",
                    ):
                        assert losses[m] == 0, (m, losses[m])
                else:
                    assert losses["priority"] == losses["numbers"] == 0
            # Each layout commits synthetic prefixes into its own temporary database.
            with tempfile.TemporaryDirectory(dir=B) as tmp:
                profile = Path(tmp) / "segments"
                shutil.copytree(d, profile, ignore=IGNORE, symlinks=True)
                summary["segments"] = pairs(profile, schema, binary, encode)
            print(label, schema, summary, flush=True)
            if nine:
                assert (
                    summary["short"][1] == len(g["short"])
                    and summary["common"][2] >= 458
                )
            else:
                # New priority entries can be absent in the archived build. Its
                # successful items remain protected by the per-key losses above.
                for m in (
                    ("numbers", "typos")
                    if label == "previous"
                    else ("priority", "numbers", "typos")
                ):
                    assert summary[m][2] == len(g[m]), m
            if label == "current":
                assert summary["unseen"][1] >= (115 if nine else 147)
                assert summary["formal"][2] >= int(
                    len(formal_words) * (0.65 if nine else 0.80)
                ), (schema, summary["formal"])
                if "previous" in result:
                    prior = result["previous"][schema]
                    for k in ("unseen", "聊天", "歧义"):
                        assert summary[k][1] >= prior[k][1] - 2, (schema, k)
                    assert summary["segments"][1] >= prior["segments"][1] - 1
                assert summary["segments"][1] >= 70
            result[label][schema] = summary
    write(B / "latency.json", json.dumps(latency, indent=1))
    write(B / "spoken.json", json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    run()

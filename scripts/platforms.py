"""Compare each layout with stable and measure fresh macOS engine processes."""

import json
import re
import shutil
from pathlib import Path
import mac
from build import lines, num
from runtime import B, C, O, H, query, measure, mac_base, deploy, write
from learning import learning


def regression(phone, desktop, t9, old_phone):
    from test import stats

    old_mac = B / "previous-desktop"
    if old_phone:
        if old_mac.exists():
            shutil.rmtree(old_mac)
        mac_base(old_mac)
        files = mac.local(C / "previous/mac")
        mac.integrate(old_mac, files)
        # Use the exact prior public dictionary before any new deduplication.
        write(old_mac / mac.CHANGES[0], files[mac.FILES[0]])
        deploy(old_mac)
    readings = json.loads(Path("data/readings.json").read_text())
    bycode = {
        (w, num(p)): p.replace(" ", "")
        for f in [
            H / "cn_dicts/base.dict.yaml",
            *sorted((O / "cn").glob("ninan*.dict.yaml")),
        ]
        for w, p, *_ in lines(f)
        if re.fullmatch("[a-z ]+", p)
    }
    cases = {
        name: [(w, bycode[w, k]) for w, k in t9[name]] for name in ("frequent", "chat")
    }
    cases["common"] = [(w, p.replace(" ", "")) for w, p in readings.items()]
    cases["priority"] = [(w, k) for w, k, *_ in lines("data/mixed.tsv")]
    keys = list(dict.fromkeys(k for g in cases.values() for w, k in g))
    report = {}
    for name, d, prior in [("mac", desktop, old_mac), ("full", phone, old_phone)]:
        current = query(d, "rime_ice", keys)
        record = {"current": stats(cases, current)}
        if old_phone:
            before = query(prior, "rime_ice", keys)
            record["previous"] = stats(cases, before)
            record["lost"] = {}
            for group, items in cases.items():
                lost = [
                    w
                    for w, k in items
                    if w in before[k][:1] and w not in current[k][:1]
                ]
                record["lost"][group] = len(lost)
                print(
                    name,
                    group,
                    record["current"][group],
                    "lost",
                    len(lost),
                    lost[:6],
                    flush=True,
                )
                assert len(lost) <= {"chat": 3, "frequent": 5}.get(group, 0)
                if group in ("common", "priority"):
                    assert all(w in current[k] for w, k in items if w in before[k])
        report[name] = record
    for name, d in [("mac", desktop), ("full", phone)]:
        expected = {
            "nifageiwo": "你发给我",
            "nidageiwo": "你打给我",
            "wokeyina": "我可以拿",
            "wokeyima": "我可以吗",
            "hyfour": "Hy4",
        }
        if name == "mac":
            expected["chadan"] = "查单"
        result = query(d, "rime_ice", list(expected) + ["githu", "chatgp"], True)
        assert all(result[k][:1] == [v] for k, v in expected.items()), result
        for k, v in [("githu", "GitHub"), ("chatgp", "ChatGPT")]:
            assert (v in result[k][:1]) == (name == "mac")
    wanted = {"643243496": "你发给我", "96539462": "我可以吗"}
    result = query(phone, "t9", wanted, True)
    assert all(result[k][:1] == [v] for k, v in wanted.items())
    assert set(p.name for p in (phone / "build").glob("*.table.bin")) == {
        "rime_ice.table.bin",
        "melt_eng.table.bin",
        "jy_chat.table.bin",
    }
    for p in [O / "mac/jy_cn.dict.yaml", H / "jy_full_cn.dict.yaml"]:
        weights = {w: int(n) for w, k, n in lines(p)}
        assert weights["我可以拿"] > 22 and weights["你打给我"] > 2
    report["learning"] = learning(phone, previous=old_phone)
    perf = {}
    for name, d, schema in [
        ("mac", desktop, "rime_ice"),
        ("full", phone, "rime_ice"),
        ("t9", phone, "t9"),
    ]:
        keys = [k for w, k in (t9["common"] if name == "t9" else cases["common"])]
        metric = "benchmark-" + name
        query(d, schema, keys, True, metric=metric)
        bins = sum(p.stat().st_size for p in (d / "build").glob("*.bin"))
        perf[name] = dict(
            compile=measure(d.name + ".deploy"),
            typing=measure(metric),
            unique_inputs=len(set(keys)),
            compiled_bytes=bins,
        )
    write(O / "performance.json", json.dumps(perf, indent=2))
    return report

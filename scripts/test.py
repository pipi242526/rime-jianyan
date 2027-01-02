import concurrent.futures as cf
import itertools
import json
import random
import re
import shutil
import sys
from pathlib import Path

from mac_test import mac_lab
from probe import stage
from runtime import B, C, H, O, base, deploy, query, runtime, write
from sources import MODEL

from build import extend, lines, num, py


def batches():
    full = json.loads(Path("data/readings.json").read_text())
    short = list(lines(O / "cn/chat_short.dict.yaml"))
    cn = [
        r
        for f in sorted((O / "cn").glob("*.dict.yaml"))
        if f.name != "chat_short.dict.yaml"
        for r in lines(f)
    ]
    en = list(lines(O / "mac/jy_en.dict.yaml"))
    chat = [
        r
        for f in sorted((O / "cn").glob("ninan_*.dict.yaml"))
        if "delta" not in f.name
        for r in lines(f)
    ]
    tech = list(lines(O / "cn/tech_cn.dict.yaml")) + list(
        lines(O / "cn/aime_cn.dict.yaml")
    )
    tech += [
        r
        for r in cn
        if re.search(
            "系统|网络|信息|技术|软件|手机|程序|数据|运营|平台|互联网|开发|计算机|电脑|人工智能|模型|芯片|智能|学习|视频|功能|游戏|链接|网站|算法|接口|更新|密码|应用|设置|科技|数字|设备|通信|电池|代码|控制|用户|管理|账号|工具|企业|输入|处理|虚拟|科技",
            r[0],
        )
    ]
    tech += [
        r
        for r in lines(H / "cn_dicts/base.dict.yaml")
        if re.search(
            "网络|信息|数据|技术|系统|平台|智能|程序|计算机|软件|电脑|开发", r[0]
        )
        and re.fullmatch("[a-z ]+", r[1])
    ]
    tech = list(dict.fromkeys((r[0], num(r[1])) for r in tech))[:1000]
    rng = random.Random(393)
    basewords = [
        (r[0], num(r[1]), int(r[2]))
        for r in lines(H / "cn_dicts/base.dict.yaml")
        if len(r) > 2
        and 2 <= len(r[0]) <= 4
        and r[2].isdigit()
        and re.fullmatch("[a-z ]+", r[1])
    ]
    basewords.sort(key=lambda x: -x[2])
    controls = [(w, k) for w, k, n in basewords[:5000]]
    picked = rng.sample(chat, 2000)
    init = lambda p: num("".join(a[0] for a in p.split()))
    abbr = [(w, k) for w, k, _ in short] + [
        (w, init(p)) for w, p, n in picked[: max(0, 1000 - len(short))]
    ]
    hold = Path("tests/holdout.txt").read_text().split()
    lng = [(w, num(py(w))) for w in hold]
    # Synthetic long-sentence stress tests, separate from untouched examples.
    for prefix, suffix in itertools.product(
        "今天 明天 后天 周一 周二 周三 周四 周五 周六 周日 下周 下个月 这周 这个月 星期一 星期二 星期三 星期四 星期五 星期六 星期日 今天早上 明天早上 后天早上 今天下午 明天下午 后天下午 今天晚上 明天晚上 后天晚上".split(),
        "我想出去走走 我准备去学校 我需要去银行 我会给你回复 我想去买东西 我想去图书馆 我打算去京都 我想去大阪 我打算在家休息 我去车站接你 我想找你聊聊 我想和朋友吃饭 我打算去看电影 我有一个面试 我想请你帮个忙 我想去超市 我们一起吃饭吧 我需要修改报告 我有时间 我准备写作业 我得去上课 我会检查一下 我打算去医院 我想出去玩 我有点事情 我们一起去吧 我准备去公司 我想去喝咖啡 我打算学习日语 我再联系你".split(),
    ):
        lng.append((prefix + suffix, num(py(prefix + suffix))))
    orig = json.loads(Path("tests/v2.json").read_text())
    t9 = {
        "short": abbr[: len(short)],
        "common": [(w, num(p)) for w, p in full.items()],
        "frequent": controls,
        "chat": [(w, num(p)) for w, p, _ in picked],
        "initials": abbr,
        "tech": tech,
        "holdout": lng[:100],
        "stress": lng[100:],
        "day": orig["day"],
        "old_abbr": orig["initial"],
    }
    keys = {
        "".join(k) for l in range(1, 4) for k in itertools.product("23456789", repeat=l)
    }
    for w, p, n in picked:
        for i in (1, 2, 3):
            keys.add(num(p)[:-i])
    keys.discard("")
    typed = list(lines(O / "mac/jy_mix.tsv"))
    for rows in (typed, lines(H / "en_dicts/cn_en.txt"), lines(H / "jy_full.txt")):
        for w, k, *_ in rows:
            assert re.fullmatch("[a-zA-Z]+", k), (w, k)
    mixed = list(
        dict.fromkeys(
            [(w, k) for w, k, *_ in lines("data/mixed.tsv")]
            + [(w, k) for w, k in typed]
            + [
                (r[0], r[1].lower())
                for r in lines(H / "en_dicts/cn_en.txt")
                if re.search("[一-鿿]", r[0])
            ]
        )
    )[:1000]
    english = [(w, k) for w, k, _ in en if k.isalpha()]
    english += [
        (r[0], r[1].lower())
        for r in lines(H / "en_dicts/en.dict.yaml")
        if re.fullmatch("[A-Za-z]{4,16}", r[1])
    ]
    eng = list(dict.fromkeys(english))[:2000]
    return (
        t9,
        sorted(keys),
        dict(
            english=eng,
            mixed=mixed,
            priority=[(w, k) for w, k, *_ in lines("data/mixed.tsv")],
            core=[
                (w, w.lower())
                for w in "GitHub ChatGPT OpenAI Docker macOS iPhone".split()
            ],
        ),
    )


def stats(groups, r):
    return {
        m: [len(x), sum(w in r[k][:1] for w, k in x), sum(w in r[k] for w, k in x)]
        for m, x in groups.items()
    }


def v2(d):
    if d.exists():
        shutil.rmtree(d)
    base(d)
    for f in Path("data/seed").glob("*.dict.yaml"):
        shutil.copy(f, d / f.name)
    extend(
        d,
        "rime_ice",
        [f.name.split(".")[0] for f in sorted(Path("data/seed").glob("*.dict.yaml"))],
    )
    deploy(d)
    return d


def safeguards(phone, desktop, t9, current):
    tests = json.loads((B / "full.json").read_text())
    tests["protected"] = [
        (w, p.replace(" ", "")) for w, p, _ in lines("data/protected.tsv")
    ]
    tests["typos"] = [
        ("今天", "jintain"),
        ("明天", "mingtiam"),
        ("学习", "xuwxi"),
        ("中国", "zhomgguo"),
        ("方向", "fangxiag"),
        ("朋友", "pwngyou"),
        ("问题", "wwnti"),
    ]
    tests["models"] = list(lines("tests/models.tsv"))
    tests["number_keys"] = list(lines("tests/numbers.tsv"))
    assert "chat_short" not in (H / "rime_ice.dict.yaml").read_text()
    assert (
        "table_translator@jy_mixed"
        not in (phone / "build/rime_ice.schema.yaml").read_text()
    )
    assert "table_translator@jy_mixed" in (phone / "build/t9.schema.yaml").read_text()
    assert "max_sentences: 3" in (phone / "build/t9.schema.yaml").read_text()
    tests["bridge"] = [(w, p.replace(" ", "")) for w, p in lines("data/bridge.tsv")]
    assert len(tests["exact"]) >= 44 and len(tests["prefixes"]) >= 60
    assert all(len(k) >= 6 for w, k in tests["prefixes"])
    assert (
        "table_translator@jy_full" not in (phone / "build/t9.schema.yaml").read_text()
    )
    result = {}
    for name, d in [("mac", desktop), ("full", phone), ("t9", phone)]:
        g = tests.copy()
        if name == "t9":
            g = {
                "models": tests["models"],
                "protected": [(w, num(p)) for w, p in tests["protected"]],
            }
        r = query(
            d,
            "t9" if name == "t9" else "rime_ice",
            [k for x in g.values() for w, k in x],
            True,
        )
        if name in ("mac", "full"):
            for key in (
                "qwensan",
                "deepseekryi",
                "deepseekvsan",
                "wifimima",
                "githubcangku",
            ):
                normalized = [
                    re.sub(r"[- ]", "", w.lower())
                    for w in query(d, "rime_ice", [key], True)[key]
                ]
                assert len(normalized) == len(set(normalized)), (name, key, normalized)
        result[name] = stats(g, r)
        for group, cases in g.items():
            limit = 1 if group in ("exact", "protected") else 8
            miss = [(w, k, r[k][:2]) for w, k in cases if w not in r[k][:limit]]
            print(name, group, result[name][group], miss[:4], flush=True)
            assert not miss, group
    old = None
    prev = C / "previous/hare"
    if prev.is_dir():
        old = B / "previous"
        if old.exists():
            shutil.rmtree(old)
        shutil.copytree(prev, old)
        deploy(old)
        compare = {n: t9[n] for n in ("short", "common", "frequent", "chat")}
        prior = query(old, "t9", [k for x in compare.values() for w, k in x])
        result["previous"] = stats(compare, prior)
        for name, group in compare.items():
            lost = [
                (w, k)
                for w, k in group
                if w in prior[k][:1] and w not in current[k][:1]
            ]
            print("previous top losses", name, len(lost), lost[:6], flush=True)
            assert len(lost) <= {"frequent": 5, "chat": 3}.get(name, 0)
            assert all(
                w in current[k]
                for w, k in group
                if w in prior[k] and name in ("short", "common")
            )
    from platforms import regression

    result["layouts"] = regression(phone, desktop, t9, old)
    return result


def grammar_test(t9, bare, reference=False):
    """Only output aggregate scores. Never package the model or a test profile."""
    name = "wanxiang_reference" if reference else "wanxiang"
    d = stage(name, grammar=True, reference=reference)
    schema = (d / "build/t9.schema.yaml").read_text()
    assert "max_sentences: 3" in schema and "wanxiang-lts-zh-hans" in schema
    cases = {n: t9[n] for n in ("short", "common", "holdout", "stress", "chat")}
    if reference:
        assert "max_homophones: 8" in schema and "collocation_max_length: 6" in schema
        assert "max_homophones: 8" not in (d / "build/rime_ice.schema.yaml").read_text()
    log = B / (name + ".t9.log")
    log.unlink(missing_ok=True)
    r = query(d, "t9", [k for g in cases.values() for _, k in g])
    assert "loading gram db:" in log.read_text()
    model = stats(cases, r)
    assert model["short"][1] == len(cases["short"])
    assert model["common"][2] >= 458
    assert any(model[k] != bare[k] for k in ("holdout", "stress")), "Model inactive"
    print(name, model, flush=True)
    return model


def run(reuse=False):
    runtime()
    phone, desktop, old = B / "phone", B / "desktop", B / "v2"
    if not reuse:
        stage()
        mac_lab()
        v2(old)
    t9, prefix, mix = batches()
    alias = json.loads((B / "alias.json").read_text())
    keys = list(
        dict.fromkeys(
            [k for g in t9.values() for w, k in g]
            + prefix
            + [p for w, p in alias.values()]
        )
    )
    alpha = list(dict.fromkeys(k for g in mix.values() for w, k in g))
    result = {}

    def job(i):
        print("testing", i, flush=True)
        if i in ("v2", "phone"):
            r = query(old if i == "v2" else phone, "t9", keys)
            write(B / (i + ".json"), json.dumps(r, ensure_ascii=False))
            return stats(t9, r)
        if i == "step":
            g = {n: t9[n] for n in ("short", "common", "holdout")}
            sk = [k for cases in g.values() for _, k in cases] + [
                k for _, k in alias.values()
            ]
            r = query(phone, "t9", sk, True)
            bad = [
                (w, k, r[k][:4])
                for w, (zh, k) in alias.items()
                if zh not in r[k][:1] or w.split("#")[0] not in r[k][:4]
            ]
            print("alias misses", bad[:5], flush=True)
            assert not bad
            return stats(g, r)
        d = phone if i != "mac" else desktop
        s = "t9" if i == "swipe" else "rime_ice"
        r = query(d, s, alpha)
        r.update(
            query(d, s, [k for m in ("core", "priority") for w, k in mix[m]], True)
        )
        print(
            i,
            "miss",
            [(w, k, r[k][:2]) for w, k in mix["priority"] if w not in r[k]][:8],
            flush=True,
        )
        return stats(mix, r)

    # Independent librime processes must never share an open database.
    with cf.ThreadPoolExecutor(3) as pool:
        futures = {i: pool.submit(job, i) for i in ("v2", "mac", "phone")}
        result = {i: j.result() for i, j in futures.items()}
    for i in ("step", "full", "swipe"):
        result[i] = job(i)
    a, b = [json.loads((B / (i + ".json")).read_text()) for i in ("v2", "phone")]
    changes = {k: [a[k][:1], b[k][:1]] for k in prefix if a[k][:1] != b[k][:1]}
    result["prefix"] = [len(prefix), len(changes), sum(len(k) <= 3 for k in changes)]
    write(B / "diff.json", json.dumps(changes, ensure_ascii=False, indent=1))
    print("counts", result, flush=True)
    for m, items in t9.items():
        lost = [
            (w, k, b[k][:1]) for w, k in items if w in a[k][:1] and w not in b[k][:1]
        ]
        if lost:
            print("lost", m, len(lost), lost[:6], flush=True)

    for i in ("full", "mac", "swipe"):
        assert (
            result[i]["priority"][2] == len(mix["priority"])
            and result[i]["core"][2] == 6
        ), (i, result[i])
        assert (
            result[i]["mixed"][0] >= 1000
            and result[i]["mixed"][2] >= 850
            and result[i]["english"][2] >= 1750
        )
    assert (
        result["step"]["short"][1] == len(t9["short"])
        and result["step"]["common"][2] >= 458
    )
    chat_codes = json.loads((B / "chat.json").read_text())
    unexpected = [
        k for k in changes if k not in chat_codes or b[k][:1] != [chat_codes[k][0]]
    ]
    result["prefix_unrelated"] = len(unexpected)
    assert result["prefix"][2] == 0 and len(unexpected) < len(prefix) * 0.08
    assert (
        "table_translator@jy_chat"
        not in (phone / "build/rime_ice.schema.yaml").read_text()
    )
    for m in ("common", "frequent", "chat", "day", "holdout", "stress"):
        assert result["phone"][m][1] >= result["v2"][m][1] - (
            {"frequent": 5, "chat": 3, "holdout": 2, "stress": 3, "common": 0}.get(m, 1)
        ), m
    skipped_path = C / "skipped_models.json"
    skipped = (
        set(json.loads(skipped_path.read_text())) if skipped_path.exists() else set()
    )
    if MODEL in skipped:
        result["wanxiang"] = {"skipped": "upstream_model_drift"}
        result["wanxiang_reference"] = {"skipped": "upstream_model_drift"}
    else:
        result["wanxiang"] = grammar_test(t9, result["phone"])
        result["wanxiang_reference"] = grammar_test(t9, result["phone"], reference=True)
    result["checks"] = safeguards(phone, desktop, t9, b)
    from chat_test import evaluate

    result["conversation"] = evaluate(t9, stats)
    write(B / "report.json", json.dumps(result, ensure_ascii=False, indent=1))
    return result


if __name__ == "__main__":
    run("--reuse" in sys.argv)

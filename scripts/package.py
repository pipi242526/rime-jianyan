import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import mac
from privacy import check_release, inspect_public
from runtime import B, C, H, O, write

from build import lines, num, py


def check_collisions(abbrev, src, rows):
    for w, p, *_ in rows:
        if num(p) in abbrev:
            raise ValueError(f"T9 shortcut collision in {src}: {w} {p} {num(p)}")


def check_delta(stats, last):
    for k in ["ninan_delta", "mixed", "english"]:
        if not 0.8 <= stats[k] / last[k] <= 1.20:
            msg = f"Unusual change {k}: {last[k]} -> {stats[k]}"
            if (
                os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch"
                or os.getenv("ALLOW_LARGE_DELTA") != "true"
            ):
                raise RuntimeError(msg)
            print("::warning::Manually approved. " + msg, flush=True)


def package():
    inspect_public(O)
    report = json.loads((B / "report.json").read_text())
    assert all(report["checks"]["layouts"]["learning"].values())
    assert "wanxiang" in report
    spoken = json.loads((B / "spoken.json").read_text())
    if "skipped" in spoken:
        raise RuntimeError("紫毫口语未完成验证，停止发布")
    if "skipped" not in spoken:
        for label in ("current", "compat"):
            assert spoken[label]["t9"]["short"][1] == report["phone"]["short"][0]
            assert spoken[label]["rime_ice"]["numbers"][1] == len(
                list(lines("tests/numbers.tsv"))
            )
    report["hare_chat"] = spoken
    version = os.environ.get(
        "VERSION", "v" + dt.datetime.now(dt.timezone.utc).strftime("%Y.%m.%d") + ".1"
    )
    assert re.fullmatch(r"v[0-9.]+", version)
    stats = json.loads((O / "state.json").read_text())["stats"]
    cn = [
        r
        for f in sorted((O / "cn").glob("*.dict.yaml"))
        if f.name != "chat_short.dict.yaml"
        for r in lines(f)
    ]
    mixed = list(lines(O / "mac/jy_mix.tsv"))
    en = list(lines(O / "mac/jy_en.dict.yaml"))
    assert len(cn) == len({w for w, p, n in cn}) and len(mixed) == len(
        set(map(tuple, mixed))
    )
    shorts = list(lines(O / "cn/chat_short.dict.yaml"))
    abbrev = {k for w, k, n in shorts}
    assert len(abbrev) == len(shorts) == stats["chat_short"] >= 400
    assert report["step"]["short"] == [len(shorts)] * 3
    assert all(re.fullmatch("[a-z]+", k) for w, k in mixed)
    for name in ("mac", "full"):
        total, _, top = report["checks"][name]["number_keys"]
        assert total == top and total > 0
    for src, rows in [
        ("cn", cn),
        ("full", lines(H / "jy_full_cn.dict.yaml")),
        ("base", lines(H / "cn_dicts/base.dict.yaml")),
        ("spoken", lines(H / "hare_spoken.dict.yaml")),
        ("latest base", lines(C / "live_base")),
    ]:
        check_collisions(abbrev, src, rows)
    assert not any(
        p.is_symlink()
        or p.name.endswith((".gram", ".bin", ".userdb", ".log"))
        or p.name.startswith(".")
        or p.name in ["user.yaml", "installation.yaml", "custom_phrase.txt"]
        for p in O.rglob("*")
    )
    if (C / "prior.json").exists():
        last = json.loads((C / "prior.json").read_text())["stats"]
        check_delta(stats, last)
    mac.verify(mac.local(O / "mac"))
    write(
        O / "mac/checksums.json",
        json.dumps(
            {
                n: hashlib.sha256((O / "mac" / n).read_bytes()).hexdigest()
                for n in mac.FILES
            },
            indent=1,
        ),
    )
    write(O / "tests.json", json.dumps(report, ensure_ascii=False, indent=1))
    shutil.copytree("licenses", O / "licenses", dirs_exist_ok=True)
    shutil.copyfile(C / "notice", O / "licenses/Ninan-current-NOTICE.md")
    for f in ["SOURCES.md", "LICENSE", "README.md"]:
        shutil.copyfile(f, O / f)
    shutil.copyfile("recipe.toml", O / "recipe.toml")
    write(O / "VERSION", version + "\n")
    tags = dict(
        chat_short="快捷码",
        bridge="跨端常用词",
        protected="聊天保护词",
        chat_daily="常用口语",
        ninan_chat="Ninan 聊天基础",
        ninan_more="Ninan 聊天扩展",
        aime_cn="AIME 智能与开发",
        tech_cn="技术与服务器",
        frost_select="白霜精选",
        themes="AI、开发与效率",
        ninan_live="Ninan 口语更新",
        ninan_delta="Ninan 综合增量",
        wan_live="万象精选",
        hot_live="白霜动态热词",
        ice_live="雾凇增量",
        aime_live="AIME 增量",
    )
    files = [
        dict(id=m, title=label, raw=(O / ("cn/" + m + ".dict.yaml")).read_text())
        for m, label in tags.items()
        if (O / ("cn/" + m + ".dict.yaml")).exists()
    ]
    assert len(files) == len(list((O / "cn").glob("*.yaml")))
    readings = json.loads(Path("data/readings.json").read_text())
    readings.update({w: p for w, p, n in cn})
    readings = {w: readings.get(w, py(w)) for w, k, n in shorts}
    alias = json.loads((B / "alias.json").read_text())
    others = [
        [w.split("#")[0], k, "中文触发", "trigger", z] for w, (z, k) in alias.items()
    ]
    codes = json.loads((B / "chat.json").read_text())
    alt = json.loads((B / "alternates.json").read_text())
    ranks = json.loads((B / "ranks.json").read_text())
    assert set(ranks) == set(codes) and set(alt) <= set(codes)
    assert len(codes) == sum(stats["chat_codes"].values())
    if "skipped" not in report["conversation"]["lts117"]:
        assert report["conversation"]["lts117"]["short"] == [len(shorts)] * 3
    hints = {
        "initial": "逐字首字母",
        "head": "首字全拼",
        "tail": "末字全拼",
        "minus1": "少一键",
        "minus2": "少两键",
        "syllable1": "少一个音节",
        "syllable2": "少两个音节",
    }
    others.extend(
        [w, k, "九键聊天", "chat", hints[kind], ranks[k][0], k in alt]
        for k, (w, kind, _) in codes.items()
    )
    others.extend(
        [w, k, "九键聊天", "chat", "同码备选", ranks[k][1], True]
        for k, w in alt.items()
    )
    full = json.loads((B / "full.json").read_text())
    labels = {
        k: label
        for group, label in [("exact", "技术缩写"), ("prefixes", "前缀补全")]
        for w, k in full[group]
    }
    others.extend(
        [
            [
                w,
                k,
                labels.get(k, "混合输入"),
                "mixed",
                "Mac / 26 键" if k in labels else "字母输入",
            ]
            for w, k in mixed
        ]
        + [[w, k, "英文输入", "en", "英文拼写"] for w, k, n in en]
    )

    def js(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        )

    site = Path("web/index.in").read_text()
    detail = (
        f"九键快捷码首选 {len(shorts)} / {len(shorts)}，常用话首选 %d / 464。中英混输前八命中，Mac %d / 1,000，全键盘 %d / 1,000。"
        % (
            report["step"]["common"][1],
            report["mac"]["mixed"][2],
            report["full"]["mixed"][2],
        )
    )
    detail += (
        " 紫毫两种布局共用中文表和本地学习库，合成词双向学习测试通过。Mac 独立中文扩展 "
        + format(stats["mac_rows"], ",")
        + " 条，按需手动更新。"
    )
    perf = json.loads((O / "performance.json").read_text())
    perf["spoken"] = json.loads((B / "latency.json").read_text())
    write(O / "performance.json", json.dumps(perf, indent=2))
    cur = spoken["current"]["t9"]
    effort = cur["effort"]["initial"]
    matched = report["conversation"]["keystrokes"]
    saved = (
        round(100 * (1 - matched["initial"] / matched["pinyin"]), 1)
        if matched["pinyin"]
        else 0
    )
    first, three, _ = effort["top"]
    total = effort["samples"]
    perf_text = (
        f"紫毫口语下的九键简拼样本共 {total} 条，首选 {first} 条（{first / total:.1%}），前三 {three} 条（{three / total:.1%}）。"
        f"另测无模型简拼首选成功的 {matched['matched']} 条，按键总数减少 {saved}%。"
        f"在口语模型下，完整输入可进前八的 {effort['eligible']} 条中，若每句先试简拼、未进前八则逐键删除后重打，"
        f"估计综合节省 {effort['net_pct']}%（{effort['attempt']} 对 {effort['full']} 次操作，负值表示多按）。"
        "选词计一次，第四至第八位另计一次展开。"
    )
    if "skipped" in report["wanxiang"]:
        detail += " 本轮万象对照模型摘要变化，已跳过该项。"
    metrics = []
    for key, title in [("t9", "九键"), ("rime_ice", "26 键")]:

        def add(label, func):
            metrics.append(
                [title + label]
                + [
                    str(func(tag)) if tag in spoken else "—"
                    for tag in ["previous", "current"]
                ]
            )

        for group, label in [
            ("聊天", "聊天首选"),
            ("unseen", "留出句首选"),
            ("segments", "分段首选"),
            ("formal", "书面语首选"),
        ]:
            add(
                label,
                lambda t: (
                    "%d / %d" % (spoken[t][key][group][1], spoken[t][key][group][0])
                ),
            )
        if key == "t9":
            for method, label in [
                ("initial", "简拼"),
                ("scenes", "场景简拼"),
                ("head", "首字打全"),
                ("tail", "末字打全"),
            ]:
                add(
                    label + "首选",
                    lambda t: (
                        "%d / %d"
                        % (
                            spoken[t][key]["effort"][method]["top"][0],
                            spoken[t][key]["effort"][method]["samples"],
                        )
                    ),
                )
        else:
            add("混输前八", lambda t: spoken[t][key]["mixed"][2])
        for field, label in [
            ("p95_ms", "单键 P95（ms）"),
            ("peak_mib", "输入峰值（MiB）"),
        ]:
            add(label, lambda t: perf["spoken"][t][key][field])
    md = "| 指标 | 上一版 | 本版 |\n|---|---:|---:|\n" + "".join(
        "| " + " | ".join(row) + " |\n" for row in metrics
    )
    html = "".join(
        "<tr>" + "".join("<td>" + cell + "</td>" for cell in row) + "</tr>"
        for row in metrics
    )
    for k, v in dict(
        VERSION=version,
        COUNT=f"{len(cn):,}",
        SHORT=str(len(shorts)),
        MIX=f"{len(mixed):,}",
        EN=f"{len(en):,}",
        QA=detail,
        PERF=perf_text,
        METRICS=html,
        OTHER=js(others),
        DATA=js(files),
        READINGS=js(readings),
    ).items():
        site = site.replace("__" + k + "__", v)
    web = B / "web"
    write(web / "index.html", site)
    code = site.split("<script>")[1].split("</script>")[0]
    write(B / "site.js", code)
    subprocess.run(["node", "--check", B / "site.js"], check=True)
    write(
        B / "browser.cjs",
        code.split("const $=")[0]
        + f"\nconst expectedShort = {len(shorts)};\n"
        + """
 const assert=require('node:assert/strict'),fs=require('node:fs');
 assert.equal(find('','chat_short').length,expectedShort);
 assert.ok(find('','chat').length>=5000);
 assert.ok(find('6626956','chat').some(r=>r.word==='你那边忙完了吗'));
 for(let q of ['我不知道','wbzd','929326'])assert.equal(find(q,'')[0].word,'我不知道');
 assert.ok(find('749697','trigger').some(r=>r.word==='AI助手'));
 assert.ok(find('githubcangku','mixed').some(r=>r.word==='GitHub仓库'));
 assert.ok(find('dockerbu','mixed').some(r=>r.word==='Docker部署'&&r.title==='前缀补全'));
 assert.ok(find('mcp','mixed').some(r=>r.word==='MCP'&&r.title==='技术缩写'));
 assert.ok(find('gptsidianyi','mixed').some(r=>r.word==='GPT-4.1'));
 assert.ok(find('6626956','chat')[0].rank===1);
 assert.ok(find('94635','chat').some(r=>r.word==='我还没到家'&&r.rank<=3));
 assert.ok(recommended(find('你在干嘛呀',''),'你在干嘛呀').key==='69469');
 assert.ok(find('docker','en').some(r=>r.word==='Docker'));
 (async()=>{for(let [n,f] of [['all',files],['nos',files.slice(1)],['only',files.slice(0,1)]])fs.writeFileSync(n+'.zip',Buffer.from(await archive(f).arrayBuffer()))})();
 """,
    )
    subprocess.run(["node", "browser.cjs"], cwd=B, check=True)
    for name, chosen in [("all", files), ("nos", files[1:]), ("only", files[:1])]:
        with zipfile.ZipFile(B / (name + ".zip")) as z:
            assert len(z.namelist()) == len(chosen) and not z.testzip()
            for f in chosen:
                assert z.read(f["id"] + ".dict.yaml").decode() == f["raw"]
    dist = B / "release"
    dist.mkdir(exist_ok=True)

    def archive(name, entries):
        with zipfile.ZipFile(
            dist / name, "w", zipfile.ZIP_DEFLATED, compresslevel=6
        ) as z:
            for n, p in sorted(entries.items()):
                z.write(p, n)
        with zipfile.ZipFile(dist / name) as z:
            assert set(z.namelist()) == set(entries) and z.testzip() is None
            for n, p in entries.items():
                assert z.read(n) == p.read_bytes()

    docs = {str(p.relative_to(O)): p for p in (O / "licenses").glob("*")}
    docs.update(
        {
            n: O / n
            for n in [
                "LICENSE",
                "SOURCES.md",
                "sources.json",
                "tests.json",
                "performance.json",
                "VERSION",
            ]
        }
    )
    archive(
        "Jianyan-Hare.zip",
        {str(p.relative_to(H)): p for p in H.rglob("*") if p.is_file()} | docs,
    )
    archive(
        "Jianyan-Mac.zip",
        {p.name: p for p in (O / "mac").glob("*")}
        | docs
        | {"mac.py": Path("scripts/mac.py"), "README.md": O / "README.md"},
    )
    archive(
        "Jianyan-CN.zip",
        {f["id"] + ".dict.yaml": O / ("cn/" + f["id"] + ".dict.yaml") for f in files},
    )
    archive("Jianyan-Offline.zip", {"index.html": web / "index.html"} | docs)
    write(
        dist / "SHA256SUMS.txt",
        "".join(
            hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n"
            for p in sorted(dist.glob("*.zip"))
        ),
    )
    prev = C / "previous.tsv"
    old = set(prev.read_text().splitlines()) if prev.exists() else set()
    vocab = {w + "\t" + p for w, p, *_ in cn + mixed + en + shorts}
    vocab.update(w + "\t" + k for k, (w, _, _) in codes.items())
    vocab.update(w + "\t" + k for k, w in alt.items())
    # Do not republish retired words or keys from an older public snapshot.
    write(O / "vocabulary.tsv", "\n".join(sorted(vocab)) + "\n")
    write(
        O / "changes.tsv",
        "变更\t词条\t编码\n"
        + "".join("新增\t" + r + "\n" for r in sorted(vocab - old)),
    )
    log = f"""# 简言拼音 {version}

九键纯中文扩展 {len(cn):,} 条，快捷码 {len(shorts)} 条，英文扩展 {len(en):,} 条，中英混输 {len(mixed):,} 条。九键中文触发 {len(alias)} 组。混输编码包含全键盘专用的 {stats["technical"]} 个技术缩写和 {stats["prefixes"]} 个前缀。

紫毫完整方案另有九键简拼 {stats["chat_codes"]["initial"]:,} 码，首末字混合简拼 {stats["chat_codes"]["head"] + stats["chat_codes"]["tail"]:,} 码，少按一至两键或音节补全 {sum(stats["chat_codes"][k] for k in ("minus1", "minus2", "syllable1", "syllable2")):,} 码，另有 {len(alt):,} 个同码备选。九键同音候选上限 3，模型由紫毫管理。

紫毫只需导入一份完整方案，九键与 26 键共用中文主表和设备内的学习库。建议在「方案 → 语法模型」选择「紫毫口语」标准版。两种布局分别调整同音候选和搭配评分。两种布局都开启上下文建议，最多生成三个整句候选。混输中的数字用拼音输入，试打 `ipvsipeizhi`、`ipvliuqingqiu`、`xiaomisuqi`。Mac 采用独立词频，提供命令行、macOS 快捷指令一键更新和 Plum 配方，无需后台任务。旧版定时任务的移除方法见 README。

{detail}

{perf_text}

### 紫毫口语同环境对照

{md}
单键延迟与峰值取三轮中位数，使用 macOS 上的 librime 1.17。输入测试为固定 22 句。混输前八按本版抽样的 1,000 组编码复测。候选对比使用同一模型，性能受运行环境影响。结果来自 Rime 引擎回归测试，未模拟 iPhone 界面或个人学习记录。

与上个版本相比，词条与编码组合新增 {len(vocab - old):,} 条，移除 {len(old - vocab):,} 条。变更表只列新增项，移除项只计数。首次发布按全部新增计。

紫毫远程导入 `pipi242526/rime-jianyan`，分支 `stable`，目录 `hare`。Jianyan-Hare 是全方案，Jianyan-CN 是供内置雾凇使用的纯中文叠加词库，两者任选。Mac 使用 Jianyan-Mac，离线查词使用 Jianyan-Offline。

[版本来源](https://github.com/pipi242526/rime-jianyan/blob/{version}/sources.json) · [词条变更](https://github.com/pipi242526/rime-jianyan/blob/{version}/changes.tsv) · [测试结果](https://github.com/pipi242526/rime-jianyan/blob/{version}/tests.json)
"""
    write(O / "CHANGELOG.md", log)
    check_release(O, dist)
    print(log)


if __name__ == "__main__":
    package()

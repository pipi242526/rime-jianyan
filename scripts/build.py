from enhance import versions, letters, spell, CN
from mac import correction_patch
import collections as co
import csv
import hashlib
import io
import json
import re
import shutil
import unicodedata as ud
import zipfile
from pathlib import Path

from opencc import OpenCC
from pypinyin import lazy_pinyin
from runtime import B, C, H, O, base, write

T = str.maketrans("abcdefghijklmnopqrstuvwxyz", "22233344455566677778889999")


def num(p):
    return p.replace(" ", "").translate(T)


def plain(s):
    s = (
        s.lower()
        .replace("ü", "v")
        .replace("ǜ", "v")
        .replace("ǚ", "v")
        .replace("ǖ", "v")
        .replace("ǘ", "v")
    )
    return "".join(c for c in ud.normalize("NFD", s) if not ud.combining(c))


def py(w):
    return " ".join(lazy_pinyin(w)).replace("lue", "lve").replace("nue", "nve")


def lines(f):
    with open(f, encoding="utf-8-sig") as r:
        for row in r:
            if not row.startswith("#") and "\t" in row:
                yield row.rstrip("\n\r").split("\t")


def rows(d):
    return lines(d)


def table(name, records):
    return (
        "# Rime dictionary\n# encoding: utf-8\n# Jianyan • GPL-3.0. See SOURCES.md and licenses/ for credits and changes.\n---\nname: "
        + name
        + '\nversion: "1.'
        + hashlib.sha256(str(records).encode()).hexdigest()[:12]
        + '"\nsort: by_weight\nuse_preset_vocabulary: false\n...\n'
        + "".join("\t".join(map(str, r)) + "\n" for r in records)
    )


def alter(p, a, b):
    s = p.read_text()
    assert a in s, (p, a)
    write(p, s.replace(a, b, 1))


def extend(d, name, entries):
    path = d / (name + ".dict.yaml")
    alter(path, "\n...\n", "\n" + "".join("  - " + n + "\n" for n in entries) + "...\n")


def chinese(w):
    return re.fullmatch("[一-鿿㐀-䶿]+", w)


def post():
    import opencc

    cc = OpenCC("t2s")
    conv = {
        b: a
        for a, b in (
            l.strip().split("\t")
            for l in open(Path(opencc.__file__).parent / "dictionary/JPVariants.txt")
            if "\t" in l
        )
        if len(b) == 1
    }
    mapping = str.maketrans(
        {
            **conv,
            "沢": "泽",
            "浜": "滨",
            "広": "广",
            "塩": "盐",
            "駅": "站",
            "県": "县",
            "埼": "埼",
            "ヶ": "之",
            "ケ": "之",
            "ノ": "之",
            "ツ": "津",
            "島": "岛",
            "関": "关",
            "戸": "户",
            "阪": "阪",
            "栃": "栃",
            "桜": "樱",
            "竜": "龙",
            "郷": "乡",
            "豊": "丰",
            "糸": "丝",
            "発": "发",
            "黒": "黑",
            "区": "区",
            "坂": "坂",
            "巻": "卷",
            "栄": "荣",
            "気": "气",
            "対": "对",
            "台": "台",
            "堺": "堺",
            "東": "东",
            "芸": "艺",
            "亀": "龟",
            "緑": "绿",
            "宮": "宫",
            "渋": "涩",
            "茨": "茨",
            "沖": "冲",
            "崎": "崎",
            "恵": "惠",
            "徳": "德",
            "釧": "钏",
            "冨": "富",
            "泉": "泉",
            "福": "福",
        }
    )

    def simp(x):
        return (
            cc.convert(x.translate(mapping))
            .replace("姫", "姬")
            .replace("筿", "筱")
            .replace("氷", "冰")
            .replace("嶋", "岛")
            .replace("韮", "韭")
            .replace("騨", "驒")
            .replace("野々", "野野")
            .replace("脇", "胁")
            .replace("栃木", "栃木")
            .replace("龙之崎", "龙崎")
        )

    with zipfile.ZipFile(C / "post.zip") as z:
        with io.TextIOWrapper(z.open("utf_ken_all.csv"), encoding="utf-8-sig") as f:
            cities = {row[7] for row in csv.reader(f) if row[7].endswith(("区", "市"))}
    assert len(cities) > 700
    return sorted(set(simp(w) for w in cities))


def lexicon(layout):
    seed = Path("data/seed")
    data = {}
    mods = {}
    short = []
    sy = co.defaultdict(set)
    for f in sorted(seed.glob("*.dict.yaml")):
        m = f.name.split(".")[0]
        if m == "chat_short":
            short = [(w, k, 1) for w, k, n in rows(f)]
            continue
        for w, p, n in rows(f):
            data[w] = (p, int(n), m)
    assert len(data) >= 19000 and len(short) >= 400
    assert len({k for _, k, _ in short}) == len(short)
    taboo = set(
        l.strip()
        for l in Path("data/exclude.txt").read_text().splitlines()
        if not l.startswith("#")
    )
    used = {k for w, k, n in short}
    numeric = layout == "t9"
    known = set()
    top = co.Counter()
    base_files = (
        [C / ("live_" + name) for name in ("8105", "base", "cn", "others", "tencent")]
        if layout == "mac"
        else sorted((H / "cn_dicts").glob("*.yaml")) + [H / "hare_spoken.dict.yaml"]
    )
    for f in base_files:
        for r in lines(f):
            w = r[0]
            known.add(w)
            if len(w) == 1 and re.fullmatch("[a-z]+", r[1]):
                sy[w].add(r[1])
            if numeric and len(r) > 2 and r[2].isdigit() and int(r[2]) > 500:
                top[num(r[1])] += int(r[2])
    assert len(known) > 1600000

    if not numeric:
        data = {w: x for w, x in data.items() if w not in known}
    if numeric:
        live = {
            r[0]
            for name in ("8105", "base", "cn", "others", "tencent")
            for r in lines(C / ("live_" + name))
        }
        comparison = dict(
            ice=len(live),
            hare=len(known),
            ice_only=len(live - known),
            hare_only=len(known - live),
        )
        print("base comparison", comparison)
        write(O / "comparison.json", json.dumps(comparison, indent=2))

    else:
        live = set()

    def add(w, p, n, m):
        if (
            w in known
            or w in data
            or w in taboo
            or not 2 <= len(w) <= 24
            or not chinese(w)
        ):
            return
        if (
            len(w) != len(p.split())
            or not re.fullmatch("[a-z]+( [a-z]+)*", p)
            or (numeric and num(p) in used)
        ):
            return
        if numeric and top[num(p)] > 500:
            n = min(22, n)
        if numeric and w == "你打给我":
            n = 2
        data[w] = (p, int(n), m)

    for w, p in lines("data/bridge.tsv"):
        if layout != "mac" and (not numeric or w in live):
            add(w, p, 90, "bridge")
    del live
    for w in Path("data/themes.txt").read_text().split():
        add(w, py(w), 135, "themes")
    for w in post():
        if all(sy[x] for x in w):
            add(w, py(w), 15, "post")
    for f in ("chat", "daily"):
        for w, n, p, *_ in lines(C / f):
            add(w, p, 180, "ninan_live")
    for f in (
        "ai-companies-products",
        "ai-terms-dev-tools",
        "internet-brands-platforms",
    ):
        for w, p, n, *_ in lines(C / f):
            add(w, p, int(n), "aime_live")
    for w, p, *_ in lines(C / "live_cn"):
        add(w, p, 90, "ice_live")
    for w, p, n, *_ in lines(C / "hotwords"):
        if w not in known and w not in data:
            add(w, p, max(12, min(180, float(n))), "ninan_delta")
    for w, *_ in lines(C / "hotwords_auto"):
        if w not in known and w not in data and chinese(w) and all(sy[x] for x in w):
            add(w, py(w), 35, "ninan_delta")
    # Only trusted types of online slang, with a bounded lifetime after removal.
    month = json.loads((C / "refs.json").read_text())["post"]
    current = int(month[:4]) * 12 + int(month[-2:])
    prev = (
        json.loads((C / "prior.json").read_text())
        if (C / "prior.json").exists()
        else {}
    )
    hot = prev.get("hot", {})
    for r in lines(C / "frost"):
        if (
            len(r) > 2
            and re.search(
                "模型|软件|智能|编程|技术|游戏|旅游|出行|学校|大学|学习|工具|网络|优化|下班|上班|好用|上课|下课|真的|好看|好吃|体验|工作|系统|手机",
                r[0],
            )
            and chinese(r[0])
        ):
            if int(r[2]) > 0 and not re.search("工作室$|^它真的$|^游戏明星计划$", r[0]):
                hot[r[0]] = [r[1], current, hot.get(r[0], [0, 0, current])[2]]
    hot = {
        w: a
        for w, a in hot.items()
        if current - a[1] <= 3 and not re.search("工作室$|^它真的$|^游戏明星计划$", w)
    }
    for w, (p, last, first) in sorted(hot.items()):
        add(
            w,
            p,
            max(5, 25 - 7 * (current - last))
            if last != current
            else 35
            if first == current
            else 65,
            "hot_live",
        )
    # Compare new entries to Wanxiang and Essay. Do not blend incompatible raw counts.
    wan = {}
    extra = []
    for f in ["duoyin", "jichu"]:
        for r in lines(C / f):
            if len(r) < 3:
                continue
            w, p, v = r[:3]
            if not v.isdigit():
                continue
            if w in data:
                if data[w][0] == plain(p):
                    wan[w] = max(int(float(v)), wan.get(w, 0))
            elif (
                w not in known
                and 4 <= len(w) <= 9
                and not re.search(
                    "^[的能把将来在但体]|[的与及不也将把还这那就才和]$", w
                )
                and int(float(v)) >= 500
                and re.search(
                    "聊天|下班|请问|现在|学校|手机|电脑|开发|服务器|网络|模型|大学|时间|帮我|有没有|可以|是不是|怎么|觉得|需要|旅游|游客|输入法|今天|明天|一下|上课|下课|回复",
                    w,
                )
            ):
                extra.append((w, plain(p), int(float(v))))
    for w, p, v in sorted(extra, key=lambda r: -r[2])[:3500]:
        add(w, p, 28, "wan_live")
    essay = {w: int(n) for w, n, *_ in lines(C / "essay") if n.isdigit() and w in data}
    protected = {w: (p, int(n)) for w, p, n in lines("data/protected.tsv")}
    for w, (p, n) in protected.items():
        if w not in data:
            add(w, p, n, "protected")
    for w, (p, n, m) in list(data.items()):
        if w in taboo:
            del data[w]
            continue
        if (
            m in ("wan_live", "ninan_delta")
            and (not numeric or w != "你打给我")
            and (wan.get(w, 0) > 200 or essay.get(w, 0) > 700)
            and (not numeric or not top[num(p)])
        ):
            n = min(200, n + 12)
        # Layout-specific frequency adjustments happen before the explicit floors.
        if layout == "full" and m in ("ninan_live", "chat_daily") and n >= 90:
            n += 15
        if layout == "mac" and m in ("aime_cn", "tech_cn", "aime_live") and n >= 40:
            n += 20
        if layout == "mac" and w == "查单":
            n = max(n, 35)
        if w in protected:
            assert p == protected[w][0], w
            n = max(n, protected[w][1])
        mods.setdefault(m, []).append((w, p, n))
    print(
        "base",
        len(known),
        "combined",
        len(data),
        "matched",
        len(wan),
        len(essay),
        flush=True,
    )
    if layout == "mac":
        assert not known.intersection(w for rs in mods.values() for w, p, n in rs)
    known.clear()
    del wan, essay
    return mods, data, short, protected, hot


def build():
    if (B / "report.json").exists():
        (B / "report.json").unlink()
    if O.exists():
        shutil.rmtree(O)
    base(H)

    def flatten(modules):
        return [r for m in sorted(modules) for r in modules[m]]

    desktop = flatten(lexicon("mac")[0])
    full_cn = flatten(lexicon("full")[0])
    mods, data, short, protected, hot = lexicon("t9")
    # English and mixed outputs stay separate from digit-only queries.
    mixed = {}
    english = {}
    alias = {}

    def en(w, code, n=75):
        if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9 .+#'&_-]{1,55}", w) and re.fullmatch(
            "[a-zA-Z][a-zA-Z0-9]{1,47}", code
        ):
            english.setdefault((w, code.lower()), int(n))

    def mix(w, k):
        if re.fullmatch(
            "[京津沪渝粤冀晋辽吉黑苏浙皖闽赣鲁豫鄂湘琼川贵云陕甘青台蒙桂藏宁新港澳][a-zA-Z]",
            w,
        ):
            return
        if len(w) == 2 and w not in (
            "B站",
            "U盘",
            "C位",
            "A股",
            "T恤",
            "i人",
            "e人",
            "IC",
            "X光",
        ):
            return
        if (
            re.search("[一-鿿]", w)
            and re.search("[a-zA-Z]", w)
            and re.fullmatch("[一-鿿a-zA-Z0-9 .+_&'-]{2,60}", w)
            and re.fullmatch("[a-zA-Z][a-zA-Z0-9]{2,66}", k)
        ):
            k = k.lower()
            # stabledb reads literal keys. Keep model names intact, spell digits in the key.
            for code in versions(w, k) or [
                re.sub(r"[0-9]+", lambda m: spell(m[0], CN), k)
            ]:
                mixed.setdefault((w, code), None)

    mixed["栓Q", "shuanq"] = None
    for w, k in lines("data/versions.tsv"):
        en(w, k)
        mix(w, k)
        for code in versions(w, k):
            mixed[w, code] = None
    for w, zh in [
        ("可灵4.0", "可灵四点零"),
        ("小米18 Pro", "小米十八专业版"),
        ("iOS 26", "苹果系统二十六"),
        ("小米SU7", "小米苏七"),
    ]:
        alias[w] = [zh, num(py(zh))]
    for w in Path("data/english.txt").read_text().split():
        en(w, re.sub("[^a-zA-Z]", "", w), 120)
    for w, k, *z in lines("data/mixed.tsv"):
        mix(w, k)
        if z:
            zh = z[0]
            p = data[zh][0] if zh in data else py(zh)
            alias[w] = [zh, num(p)]
    for f in (
        "ai-companies-products",
        "ai-terms-dev-tools",
        "internet-brands-platforms",
    ):
        for w, p, n, *_ in lines(C / f):
            k = p.replace(" ", "")
            for code in versions(w, k):
                mixed[w, code] = None
            en(w, k, n)
            mix(w, k)
    for line in Path("data/products.txt").read_text().splitlines():
        brands, suffixes = line.split("|")
        for brand in brands.split():
            for suffix in suffixes.split():
                mix(
                    brand + suffix,
                    re.sub("[^a-z0-9]", "", brand.lower())
                    + py(suffix).replace(" ", ""),
                )
    for w, k, *_ in lines(C / "mixed"):
        code = plain(k).replace("'", "").replace(" ", "")
        mix(w, code)
        if len(code) >= 5:
            en(w, code, 50)
    for w, k, *_ in lines(C / "live_mix"):
        mix(w, k)
    for w, k, *_ in lines(C / "live_en"):
        if len(k) >= 4:
            en(w, k, 48)
    for w in re.findall(
        r"^([A-Za-z][A-Za-z0-9.+# -]{3,25}):\n  type: programming",
        (C / "languages").read_text(),
        re.M,
    ):
        if len(w) > 4 and " " not in w:
            en(w, w, 35)
    orig = {(r[0], r[1]) for r in lines(H / "en_dicts/cn_en.txt")}
    assert all(re.fullmatch("[a-z]+", k) for w, k in mixed)
    mixrows = [(w, k) for w, k in mixed if (w, k) not in orig]
    enrows = [(w, k, n) for (w, k), n in english.items()]
    assert len(mods["ninan_delta"]) > 20000 and 46000 < len(data) < 115000
    for m, rs in mods.items():
        write(O / ("cn/" + m + ".dict.yaml"), table(m, rs))
    write(O / "cn/chat_short.dict.yaml", table("chat_short", short))
    write(H / "jy/jy_en.dict.yaml", table("jy_en", enrows))
    # Preserve the existing rime_ice learning database for both layouts.
    write(H / "jy_full_cn.dict.yaml", table("jy_full_cn", full_cn))
    extend(H, "rime_ice", ["jy_full_cn"])
    alter(
        H / "rime_ice.schema.yaml",
        "  dictionary: rime_ice",
        "  user_dict: rime_ice\n  prism: rime_ice\n  dictionary: rime_ice",
    )
    alter(
        H / "t9.schema.yaml",
        "  prism: t9",
        "  dictionary: rime_ice\n  user_dict: rime_ice\n  prism: t9",
    )
    alter(H / "t9.schema.yaml", "  max_sentences: 1", "  max_sentences: 3")
    extend(H, "melt_eng", ["jy/jy_en"])
    mtxt = "".join(w + "\t" + k + "\n" for w, k in mixrows)
    q = H / "en_dicts/cn_en.txt"
    write(q, q.read_text().rstrip() + "\n" + mtxt)
    alter(H / "rime_ice.schema.yaml", "name: 雾凇拼音", "name: 简言拼音")
    alter(H / "t9.schema.yaml", "name: 中文九键", "name: 简言九键")
    alter(
        H / "t9.schema.yaml",
        "    - table_translator@melt_eng_letters",
        "    - table_translator@cn_en\n    - table_translator@jy_mixed\n    - table_translator@melt_eng_letters",
    )
    q = H / "t9.schema.yaml"
    write(
        q,
        q.read_text()
        + """
jy_mixed:
  dictionary: ""
  user_dict: jy_mixed
  db_class: stabledb
  enable_completion: false
  enable_sentence: false
  initial_quality: 10
cn_en:
  enable_completion: false
""",
    )
    for w, (zh, k) in list(alias.items()):
        for a, b, _ in short:
            if a == zh:
                alias[w + "#short"] = [zh, b]
    write(
        H / "jy_mixed.txt",
        "# Rime table\n#@/db_name\tjy_mixed.txt\n#@/db_type\ttabledb\n"
        + "".join(
            zh + "\t" + k + "\t100\n" + w.split("#")[0] + "\t" + k + "\t10\n"
            for w, (zh, k) in alias.items()
        )
        + "".join(
            w + "\t" + num(p) + "\t50\n"
            for w, (p, n) in protected.items()
            if w in {"早呀", "睡饱", "小时前"}
        ),
    )
    # Stabledb matches the entire numeric input, keeping shortcuts out of the pinyin lexicon.
    t9_table = H / "jy_mixed.txt"
    entries = t9_table.read_text().splitlines()
    entries += [f"{w}\t{k}\t100" for w, k, _ in short]
    entries += [f"{w}\t{num(p)}\t50" for w, p in lines("data/t9_priority.tsv")]
    write(t9_table, "\n".join(dict.fromkeys(entries)) + "\n")
    from chat import build_chat

    shutil.copyfile("data/t9.custom.yaml", H / "t9.custom.yaml")
    mac = O / "mac"
    write(
        mac / "jy_cn.dict.yaml",
        table("jy_cn", desktop),
    )
    write(mac / "jy_en.dict.yaml", table("jy_en", enrows))
    exact, prefixes = letters(lines, list(mixed) + list(orig))
    full = "".join(
        w + "\t" + k + "\n" for w, k in exact + prefixes if (w, k) not in mixed
    )
    mac_orig = {(r[0], r[1]) for r in lines(C / "live_mix")}
    mac_mixed = [(w, k) for w, k in mixed if (w, k) not in mac_orig]
    write(mac / "jy_mix.tsv", "".join(w + "\t" + k + "\n" for w, k in mac_mixed) + full)
    write(
        B / "full.json",
        json.dumps(dict(exact=exact, prefixes=prefixes), ensure_ascii=False),
    )
    write(
        H / "jy_full.txt",
        "# Rime table\n#@/db_name\tjy_full.txt\n#@/db_type\ttabledb\n" + full,
    )
    schema = H / "rime_ice.schema.yaml"
    alter(
        schema,
        "    - script_translator",
        "    - table_translator@jy_full\n    - script_translator",
    )
    write(
        schema,
        schema.read_text()
        + """
jy_full:
  dictionary: ""
  user_dict: jy_full
  db_class: stabledb
  enable_completion: false
  enable_sentence: false
  initial_quality: 9
  comment_format: ["xform/^.+$//"]
""",
    )
    patch = H / "rime_ice.custom.yaml"
    alter(
        patch,
        "  translator/sentence_cutoff_threshold: 0.10",
        "  translator/sentence_cutoff_threshold: 0.20",
    )
    write(
        patch,
        correction_patch(patch.read_text()) + Path("data/full.patch.yaml").read_text(),
    )
    counts = build_chat(lines, num)
    alter(
        H / "t9.schema.yaml",
        "  dependencies:\n",
        "  dependencies:\n    - jy_chat\n",
    )
    alter(
        H / "t9.schema.yaml",
        "    - table_translator@jy_mixed",
        "    - table_translator@jy_mixed\n    - table_translator@jy_chat",
    )
    with (H / "t9.schema.yaml").open("a") as f:
        f.write("""
jy_chat:
  dictionary: jy_chat
  prism: jy_chat
  enable_user_dict: false
  enable_completion: false
  enable_sentence: false
  enable_encoder: false
  encode_commit_history: false
  initial_quality: 2
  comment_format: ["xform/^.+$//"]
""")
    stats = {m: len(rs) for m, rs in mods.items()}
    stats.update(
        chat_short=len(short),
        chat_codes=counts,
        english=len(enrows),
        mixed=len(mixrows) + len(full.splitlines()),
        prefixes=len(prefixes),
        technical=len(exact),
        aliases=len(alias),
        mac_rows=len(desktop),
        full_rows=len(full_cn),
        t9_rows=len(data),
    )
    print(stats, flush=True)
    write(
        O / "state.json",
        json.dumps(dict(hot=hot, stats=stats), ensure_ascii=False, sort_keys=True),
    )
    write(B / "alias.json", json.dumps(alias, ensure_ascii=False))
    shutil.copyfile(C / "sources.json", O / "sources.json")


if __name__ == "__main__":
    build()

"""Generate exact T9 aliases outside the shared pinyin/prism and learning tables."""

import hashlib
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

from runtime import C, H, B, O, write, runtime, deploy, query


def build_chat(lines, num):
    reserved = {k for _, k, *_ in lines(H / "jy_mixed.txt")}
    excluded = set(Path("data/exclude.txt").read_text().splitlines())
    sources = {}
    for src in [C / "chat", C / "daily", Path("data/chat.tsv")]:
        for w, n, p, *rest in lines(src):
            if (
                not n.isdigit()
                or w in excluded
                or len(w) != len(p.split())
                or not re.fullmatch("[一-鿿]{4,10}", w)
                or not re.fullmatch("[a-z]+( [a-z]+)+", p)
            ):
                continue
            score = int(rest[3]) if len(rest) > 3 and rest[3].isdigit() else int(n)
            if w.endswith(("吗", "嘛", "呢", "了吗", "吧", "呀", "啊")):
                score += 150
            sources[w, p] = max(sources.get((w, p), 0), score)

    # Prevent aliases from displacing any explicit full reading, not just common words.
    pending = defaultdict(dict)
    for (w, p), weight in sources.items():
        full = num(p)
        first = num("".join(s[0] for s in p.split()))
        if len(first) >= 5:
            pending[first][w] = (weight, "initial")
        for trim in (1, 2):
            if len(full) - trim >= 9:
                pending[full[:-trim]][w] = (weight, "minus" + str(trim))

    # Keep longer partial syllables out of existing initial and digit slots.
    tails = defaultdict(dict)
    for (w, p), weight in sources.items():
        syllables = p.split()
        for count in (1, 2):
            k = num("".join(syllables[:-count]))
            if len(syllables) - count >= 4 and len(k) >= 11 and k not in pending:
                tails[k][w] = (weight, "syllable" + str(count))
    pending.update(tails)
    choices = {}
    for k, rows in pending.items():
        if k in reserved or len(rows) != 1:
            continue
        w, (weight, kind) = next(iter(rows.items()))
        choices[k] = (w, kind, weight)
    # Keep every existing unique code. New aliases only occupy unassigned slots.
    # Same-key alternatives never replace an existing primary or a complete reading.
    extra = defaultdict(dict)
    for (w, p), score in sources.items():
        if 5 <= len(w) <= 8:
            extra[num("".join(x[0] for x in p.split()))][w] = score
    # Supplement common spoken patterns from the upstream lexicon, not evaluation sentences.
    for w, p, *_ in lines(C / "live_cn"):
        if (
            w not in excluded
            and 5 <= len(w) <= 8
            and w[0] in "我你咱他她"
            and w[-1] in "了吧吗呀呢啊哦家到去来啦嘛"
            and len(p.split()) == len(w)
            and re.fullmatch("[a-z]+( [a-z]+)+", p)
        ):
            # Prefer a distinct arrival / journey intent to another generic reply.
            weight = (
                380 if w.endswith(("到家", "就到", "到了", "下车", "回家")) else 145
            )
            extra[num("".join(x[0] for x in p.split()))].setdefault(w, weight)
    alternates = {}
    for k, group in extra.items():
        if k in reserved:
            continue
        ordered = sorted(group, key=lambda w: (-group[w], w))
        if k not in choices and (
            len(ordered) <= 3 or (len(ordered) <= 5 and group[ordered[1]] >= 370)
        ):
            w = ordered[0]
            choices[k] = (w, "initial", group[w])
        if k in choices and choices[k][1] == "initial":
            alt = next((v for v in ordered if v != choices[k][0]), None)
            if alt and (len(group) <= 3 or (len(group) <= 5 and group[alt] >= 370)):
                alternates[k] = alt
    # A complete first or last syllable distinguishes phrases sharing the same initials.
    hybrid = defaultdict(set)
    for (w, p), score in sources.items():
        if not 5 <= len(w) <= 8 or (score < 400 and w[0] not in "我你咱"):
            continue
        syll = p.split()
        for i, kind in [(0, "head"), (-1, "tail")]:
            code = [s[0] for s in syll]
            code[i] = syll[i]
            k = num("".join(code))
            if (
                len(w) < len(k) < len(num(p)) - 2
                and k not in reserved
                and k not in pending
                and k not in choices
            ):
                hybrid[k].add((w, kind))
    for k, items in hybrid.items():
        if len(items) == 1:
            w, kind = next(iter(items))
            choices[k] = (w, kind, 300)
    chars = defaultdict(set)
    for f in [
        H / "cn_dicts/8105.dict.yaml",
        H / "cn_dicts/base.dict.yaml",
        H / "cn_dicts/ext.dict.yaml",
        H / "cn_dicts/others.dict.yaml",
        H / "hare_spoken.dict.yaml",
        H / "jy_full_cn.dict.yaml",
        C / "live_8105",
        C / "live_others",
        C / "live_base",
        C / "live_cn",
        *sorted((O / "cn").glob("*.dict.yaml")),
    ]:
        for w, p, *_ in lines(f):
            k = num(p)
            if len(w) == 1 and k.isdigit():
                chars[w].add(k)
            choices.pop(k, None)
    for _, p in sources:
        choices.pop(num(p), None)
    # Tencent rows often rely on the single-character table. Include alternate
    # readings, pruning partial paths that cannot collide with any proposed key.
    prefixes = {k[:i] for k in choices for i in range(1, len(k) + 1)}
    for f in [H / "cn_dicts/tencent.dict.yaml", C / "live_tencent"]:
        for w, p, *_ in lines(f):
            if p.isdigit():
                keys = {""}
                for c in w:
                    keys = {
                        k + digit
                        for k in keys
                        for digit in chars.get(c, ())
                        if k + digit in prefixes
                    }
                    if not keys:
                        break
                for key in keys:
                    choices.pop(key, None)
            else:
                choices.pop(num(p), None)
    # Ask an isolated engine without chat aliases. A composed phrase may be
    # missing from every source table, yet be the user's natural first choice.
    runtime()
    probe = B / "unassisted"
    if probe.exists():
        shutil.rmtree(probe)
    shutil.copytree(H, probe)
    deploy(probe)
    checked = [
        k
        for k, (_, kind, _) in choices.items()
        if kind in ("initial", "syllable2", "head", "tail")
    ]
    prior = query(probe, "t9", sorted(checked))
    for k in checked:
        w, kind, _ = choices[k]
        if not prior[k]:
            continue
        top = prior[k][0]
        if (
            (kind in ("head", "tail") and len(top) >= len(w) and top != w)
            or (kind == "initial" and len(top) == len(k) and top != w)
            or (kind == "syllable2" and top == w[:-2])
        ):
            del choices[k]
    print(
        "Protected composed candidates",
        len(checked) - sum(k in choices for k in checked),
        flush=True,
    )
    rows = sorted(choices.items())
    # A complete code always wins over a partially typed phrase.
    assert not reserved.intersection(choices)
    assert len(rows) >= 5000
    body = "".join(f"{w}\t{k}\t{n}\n" for k, (w, kind, n) in rows)
    alternates = {k: alternates[k] for k in sorted(alternates) if k in choices}
    body += "".join(f"{w}\t{k}\t1\n" for k, w in alternates.items())
    write(B / "alternates.json", json.dumps(alternates, ensure_ascii=False))
    version = "1." + hashlib.sha256(body.encode()).hexdigest()[:12]
    write(
        H / "jy_chat.dict.yaml",
        "# Rime dictionary\n"
        "# encoding: utf-8\n"
        "# Jianyan T9 chat aliases (compiled read-only, excluded from userdb).\n"
        "---\n"
        "name: jy_chat\n"
        f'version: "{version}"\n'
        "sort: by_weight\n"
        "use_preset_vocabulary: false\n"
        "...\n" + body,
    )
    write(
        H / "jy_chat.schema.yaml",
        "# Rime schema\n"
        "# encoding: utf-8\n"
        "# Dependency-only schema to compile jy_chat into mmap binary tables.\n"
        "schema:\n"
        "  schema_id: jy_chat\n"
        "  name: 简言九键补全\n"
        '  version: "1"\n'
        "\n"
        "speller:\n"
        '  alphabet: "23456789"\n'
        '  delimiter: " "\n'
        "\n"
        "translator:\n"
        "  dictionary: jy_chat\n"
        "  prism: jy_chat\n"
        "  enable_user_dict: false\n"
        "  enable_completion: false\n"
        "  enable_sentence: false\n"
        "  enable_encoder: false\n"
        "  encode_commit_history: false\n",
    )
    write(B / "chat.json", json.dumps(choices, ensure_ascii=False, sort_keys=True))
    return {
        kind: sum(v[1] == kind for v in choices.values())
        for kind in (
            "initial",
            "minus1",
            "minus2",
            "syllable1",
            "syllable2",
            "head",
            "tail",
        )
    }

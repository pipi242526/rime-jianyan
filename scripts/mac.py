"""Manual Mac data installer for a Rime Ice profile. No network upload or remote code."""

import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

APP = Path("/Library/Input Methods/Squirrel.app/Contents")
ROOT = Path.home() / "Library/Rime"
STATE = Path.home() / "Library/Application Support/JianyanManual"
REPO = "pipi242526/rime-jianyan"
FILES = ["jy_cn.dict.yaml", "jy_en.dict.yaml", "jy_mix.tsv"]
CHANGES = [
    "cn_dicts/jy_cn.dict.yaml",
    "en_dicts/jy_en.dict.yaml",
    "en_dicts/jy_mix.txt",
    "rime_ice_local.dict.yaml",
    "melt_eng_local.dict.yaml",
    "rime_ice.custom.yaml",
    "melt_eng.custom.yaml",
    "en_dicts/jy_tech.txt",
]


def put(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.is_symlink():
        raise ValueError("symlink " + str(p))
    if isinstance(b, str):
        b = b.encode()
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        f.write(b)
    os.replace(f.name, p)


def verify(files):
    if sorted(files) != sorted(FILES):
        raise ValueError("file list")
    for n, s in files.items():
        if not 100 < len(s) < 9500000:
            raise ValueError(n)
        if n.endswith(".yaml"):
            h, sep, s = s.partition("\n...\n")
            if not sep or not re.fullmatch(
                r"(?:#[^\n]*\n)*---\nname: "
                + n.split(".")[0]
                + r'\nversion: "[a-z0-9.]+"\nsort: by_weight\nuse_preset_vocabulary: false',
                h,
            ):
                raise ValueError(n + " header")
        pattern = {
            "jy_cn.dict.yaml": "[一-鿿㐀-䶿]{1,40}\\t[a-z ]+\\t[0-9]{1,6}",
            "jy_en.dict.yaml": "[a-zA-Z][a-zA-Z0-9 .+#'&_-]{1,55}\\t[a-z][a-z0-9]+\\t[0-9]{1,6}",
            "jy_mix.tsv": "[一-鿿a-zA-Z0-9 .+_&'-]{2,60}\\t[a-z]+",
        }[n]
        if any(not re.fullmatch(pattern, l) for l in s.splitlines()):
            raise ValueError(n + " invalid rows")
        if (
            len(s.splitlines())
            < {"jy_cn.dict.yaml": 46000, "jy_en.dict.yaml": 1500, "jy_mix.tsv": 600}[n]
        ):
            raise ValueError(n + " truncated")


# Typos in the full keyboard only. Existing local spelling policies take priority.
CORRECTIONS = (
    [
        "abbrev/^([qtpdjlxbnm])ian$/$1" + x + "/"
        for x in ("ain", "iam", "isn", "iwn", "iab")
    ]
    + ["abbrev/^([a-z]+[aeio])ng$/$1" + x + "/" for x in ("mg", "nh", "bg")]
    + [
        "fuzz/^yin$/yon/",
        "abbrev/^([jqx])iang$/$1iag/",
        "abbrev/^([wrtpsdfgklzcbnm]|sh|ch|zh)eng$/$1wng/",
        "abbrev/^([jqx])ue$/$1uw/",
        "abbrev/^([zcs]h|[wrtpsdfgklzcbnm])en$/$1wn/",
        "abbrev/^hang$/hwng/",
        "abbrev/^([jqx])iong$/$1iog/",
        "abbrev/^([jqx])iong$/$1og/",
        "abbrev/^(g|k|h|zh|ch|sh)uang$/$1uag/",
        "abbrev/^(g|k|h|ch|sh)uang$/$1ung/",
    ]
)


def correction_patch(s):
    if "speller/algebra" in s or re.search(r"^\s*speller:", s, re.M):
        return s
    return (
        s
        + '\n  # 简言全拼纠错\n  "speller/algebra/+":\n'
        + "".join("    - " + r + "\n" for r in CORRECTIONS)
    )


def personal(d, files):
    def read(name):
        p = d / name
        return p.read_text(encoding="utf-8-sig") if p.is_file() else ""

    def rows(name):
        for row in read(name).splitlines():
            if "\t" in row and not row.startswith("#"):
                yield row.split("\t")

    words = {
        w
        for name in ("user_local", "jy_private")
        for w, *_ in rows("cn_dicts/" + name + ".dict.yaml")
    }
    codes = {
        k.lower().strip()
        for name in ("custom_phrase.txt", "en_dicts/cn_en_local.txt")
        for w, k, *_ in rows(name)
    }
    # A user's explicit phrase or mixed code wins. Pinned candidates still need a source.
    # Scan only installed public tables. Respect alternate pronunciations.
    installed = {}
    for w, p, _ in (
        line.split("\t")
        for line in files["jy_cn.dict.yaml"].split("\n...\n", 1)[1].splitlines()
    ):
        installed[w] = p
    for name in ("8105", "base", "ext", "tencent", "others"):
        f = d / ("cn_dicts/" + name + ".dict.yaml")
        if f.is_file():
            with f.open(encoding="utf-8-sig") as stream:
                for line in stream:
                    w, tab, tail = line.partition("\t")
                    if tab and w in installed:
                        code = tail.split("\t", 1)[0].strip()
                        if code.isdigit() or installed[w] == code:
                            words.add(w)
    result = files.copy()
    for n in FILES:
        head, sep, body = (
            files[n].partition("\n...\n") if n.endswith("yaml") else ("", "", files[n])
        )

        def keep(row):
            w, k, *_ = row.split("\t")
            return k.replace(" ", "") not in codes and (
                n != "jy_cn.dict.yaml" or w not in words
            )

        filtered = "".join(row + "\n" for row in body.splitlines() if keep(row))
        if filtered != body:
            head = re.sub(
                r'version: "[a-z0-9.]+"',
                'version: "1.'
                + hashlib.sha256(filtered.encode()).hexdigest()[:12]
                + '"',
                head,
            )
            result[n] = head + sep + filtered
    return result


def patch_config(text, settings, schema="", tech=False):
    """Edit only a conventional block patch. Keep other YAML and comments verbatim."""
    parts = list(re.finditer(r"(?m)^(?:patch|'patch'|\"patch\"):[ ]*(?:#.*)?$", text))
    if len(parts) != 1:
        raise ValueError("Expected a single block patch")
    start = parts[0].end()
    top = re.search(r"(?m)^[^ #\r\n]", text[start:])
    end = start + top.start() if top else len(text)
    body = text[start:end].strip("\n")
    active = [
        l for l in body.splitlines() if l.strip() and not l.lstrip().startswith("#")
    ]
    if any(not l.startswith("  ") for l in active) or (
        active and min(len(l) - len(l.lstrip()) for l in active) != 2
    ):
        raise ValueError("Expected two-space Rime patch")
    keys = {}
    for line in active:
        if line.startswith("   "):
            continue
        key, sep, value = line.strip().partition(":")
        key = key.strip().strip("\"'")
        if not sep or key in keys or key == "<<":
            raise ValueError("Ambiguous Rime patch")
        keys[key] = value.split("#", 1)[0].strip().strip("\"'")
    extra = []
    for k, v in settings.items():
        if k in keys:
            if keys[k] != v:
                raise ValueError("Conflicting customization " + k)
        elif k.split("/")[0] in keys:
            raise ValueError("Review nested customization " + k)
        else:
            extra.append("  " + k + ": " + v)
    if schema:
        # Only migrate the exact legacy block written by this installer.
        old = '  # 简言拼音 · 精确匹配中英混输\n  "engine/translators/+":\n    - table_translator@jy_mix\n'
        legacy = (
            old
            + '  jy_mix:\n    dictionary: ""\n    user_dict: en_dicts/jy_mix\n    db_class: stabledb\n    enable_completion: false\n    enable_sentence: false\n    initial_quality: 1.15'
        )
        if legacy in body and re.search(
            re.escape(legacy) + r"(?=\n(?:\n|  \S)|\Z)", body
        ):
            body = body.replace(legacy, "", 1).rstrip("\n")
            keys.pop("jy_mix")
        code = "\n".join(l.split("#", 1)[0] for l in body.splitlines())
        if tech and "table_translator@jy_tech" not in code:
            if "engine/translators/@before 1" in keys or "jy_tech" in keys:
                raise ValueError("Conflicting translator order")
            extra.append("""  # 简言拼音 · 仅完整技术缩写
  "engine/translators/@before 1": table_translator@jy_tech
  jy_tech:
    dictionary: ""
    user_dict: en_dicts/jy_tech
    db_class: stabledb
    enable_completion: false
    enable_sentence: false
    comment_format: ["xform/^.+$//"]
    initial_quality: 9""")
        if "table_translator@jy_mix" not in code:
            if "jy_mix" in keys or "engine/translators" in keys or "engine" in keys:
                raise ValueError("Conflicting translator patch")
            # Insert before the original GC slot without consuming a user's @before last.
            block = schema.partition("\n  translators:\n")[2]
            block = re.split(r"(?m)^  [^ #\n]", block, 1)[0]
            items = re.findall(r"(?m)^    - ([^ #\n]+)", block)
            if "lua_translator@*force_gc" not in items:
                raise ValueError("Expected Rime Ice translator layout")
            gc_index = items.index("lua_translator@*force_gc") + (1 if tech else 0)
            slot = "engine/translators/@before " + str(gc_index)
            if slot in keys:
                raise ValueError("Conflicting translator order")
            extra.append(f'''  # 简言拼音 · 精确匹配中英混输
  "{slot}": table_translator@jy_mix
  jy_mix:
    dictionary: ""
    user_dict: en_dicts/jy_mix
    db_class: stabledb
    enable_completion: false
    enable_sentence: false
    comment_format: ["xform/^.+$//"]
    initial_quality: 1.15''')
        if not any(k == "speller" or k.startswith("speller/algebra") for k in keys):
            extra.append(correction_patch("").strip("\n"))
    if not extra:
        return text
    return (
        text[:start]
        + "\n"
        + "\n".join(filter(None, [body, *extra]))
        + "\n"
        + text[end:]
    )


def integrate(d, files):
    verify(files)
    files = personal(d, files)
    tech = [
        r
        for r in files["jy_mix.tsv"].splitlines()
        if r.split("\t")[0].lower() == r.split("\t")[1]
    ]
    if len(tech) > 100:
        raise ValueError("Unexpected technical shorthand count")
    if tech:
        put(
            d / CHANGES[7],
            "# Rime table\n#@/db_name\tjy_tech.txt\n#@/db_type\ttabledb\n"
            + "\n".join(tech)
            + "\n",
        )
    elif (d / CHANGES[7]).exists():
        put(
            d / CHANGES[7],
            "# Rime table\n#@/db_name\tjy_tech.txt\n#@/db_type\ttabledb\n",
        )
    tech_set = set(tech)
    for name, file in zip(CHANGES[:3], FILES):
        body = files[file]
        if file.endswith("tsv"):
            mix_rows = [r for r in body.splitlines() if r not in tech_set]
            body = (
                "# Rime table\n#@/db_name\tjy_mix.txt\n#@/db_type\ttabledb\n"
                + "\n".join(mix_rows)
                + "\n"
            )
        put(d / name, body)
    for name, orig, extra, remove in [
        (
            CHANGES[3],
            "rime_ice",
            "cn_dicts/jy_cn",
            ["cn_dicts/ninan", "cn_dicts/ninan_auto", "cn_dicts/aime"],
        ),
        (CHANGES[4], "melt_eng", "en_dicts/jy_en", ["en_dicts/aime_en"]),
    ]:
        f = d / name
        if f.exists():
            s = f.read_text()
        else:
            a = (d / (orig + ".dict.yaml")).read_text()
            tables = re.findall(r"^  - ([a-zA-Z0-9_/]+)", a, re.M)
            if len(tables) < 2:
                raise ValueError("Expected Rime Ice")
            if orig == "rime_ice":
                tables.append("rime_ice")
            s = (
                "---\nname: "
                + orig
                + '_local\nversion: "1"\nimport_tables:\n'
                + "".join("  - " + k + "\n" for k in tables)
                + "...\n"
            )
        if extra not in s:
            s = "\n".join(
                l
                for l in s.split("\n")
                if l.strip().split("#")[0].strip() not in ["- " + v for v in remove]
            )
            if "\n...\n" not in s:
                raise ValueError(name)
            put(f, s.replace("\n...\n", "\n  - " + extra + "\n...\n", 1))
    for name, settings in [
        (
            CHANGES[5],
            {
                "translator/dictionary": "rime_ice_local",
                "translator/user_dict": "rime_ice",
                "radical_reverse_lookup/dictionary": "rime_ice_local",
                "melt_eng/dictionary": "melt_eng_local",
            },
        ),
        (CHANGES[6], {"translator/dictionary": "melt_eng_local"}),
    ]:
        f = d / name
        s = f.read_text() if f.exists() else "patch:\n"
        schema = (d / "rime_ice.schema.yaml").read_text() if name == CHANGES[5] else ""
        s = patch_config(s, settings, schema, bool(tech))
        if not f.exists() or f.read_text() != s:
            put(f, s)


def local(d):
    return {n: (d / n).read_text() for n in FILES}


def stage(d):
    def ignore(path, names):
        return [
            f
            for f in names
            if f in ("build", "sync", "user.yaml", "installation.yaml")
            or f.endswith((".userdb", ".userdb.txt", ".gram", ".log"))
            or f.startswith(".")
            or (Path(path) / f).is_symlink()
        ]

    shutil.copytree(ROOT, d, ignore=ignore)
    (d / "build").mkdir(exist_ok=True)


def download(tmp, version=None):
    version = version or fetch_version()
    if not re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", version):
        raise ValueError("无法确定远程版本，已保留本地安装")

    def get(url, dst):
        subprocess.run(
            [
                "/usr/bin/curl",
                "--proto",
                "=https",
                "--proto-redir",
                "=https",
                "-fsSL",
                "--max-time",
                "90",
                "--retry",
                "2",
                "--max-filesize",
                "10000000",
                url,
                "-o",
                dst,
            ],
            check=True,
        )

    url = "https://raw.githubusercontent.com/" + REPO + "/" + version + "/mac/"
    get(url + "checksums.json", tmp / "checksums")
    checks = json.loads((tmp / "checksums").read_text())
    if set(checks) != set(FILES):
        raise ValueError("Unexpected manifest")
    for n in FILES:
        get(url + n, tmp / n)
        if hashlib.sha256((tmp / n).read_bytes()).hexdigest() != checks[n]:
            raise ValueError(n + " checksum")
    return local(tmp)


def checkstage(d):
    subprocess.run(
        [APP / "MacOS/rime_deployer", "--build", d, d, d / "build"],
        check=True,
        cwd=d,
        timeout=180,
    )
    if not compiled(d):
        raise ValueError("Compilation failed")


def translator_order(d):
    text = (d / "build/rime_ice.schema.yaml").read_text()
    block = text.partition("\n  translators:\n")[2]
    return tuple(
        re.findall(
            r'(?m)^    - "?([^"\n]+)"?$', re.split(r"(?m)^  [^ \n]", block, 1)[0]
        )
    )


def compiled(d):
    p = d / "build/rime_ice.schema.yaml"
    if not p.is_file():
        return False
    schema = p.read_text()
    return (
        translator_order(d).count("table_translator@jy_mix") == 1
        and all(
            re.search(
                rf'(?m)^{section}:\n(?:  .*\n)*?  dictionary: "?rime_ice_local"?$',
                schema,
            )
            for section in ("translator", "radical_reverse_lookup")
        )
        and all(
            (d / "build" / (n + ".table.bin")).exists()
            for n in ["rime_ice_local", "melt_eng_local"]
        )
    )


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def snapshot(d):
    return {n: digest(d / n) for n in CHANGES}


BINS = ["build/" + n + "_local.table.bin" for n in ("rime_ice", "melt_eng")]
PRIVATE = (
    "cn_dicts/jy_private.dict.yaml",
    "cn_dicts/user_local.dict.yaml",
    "custom_phrase.txt",
    "en_dicts/cn_en_local.txt",
)


def installed(state):
    path = state / "installed.json"
    return json.loads(path.read_text()) if path.exists() else {}


def record(root, state, version):
    data = {
        "version": version,
        "files": snapshot(root),
        "compiled": {n: digest(root / n) for n in BINS},
        "private": {n: digest(root / n) for n in PRIVATE},
    }
    put(state / "installed.json", json.dumps(data, indent=2))


def backup(root, save):
    put(save / "before.json", json.dumps(snapshot(root)))
    for n in CHANGES:
        if (root / n).is_file():
            put(save / n, (root / n).read_bytes())


def restore(root, save):
    before = json.loads((save / "before.json").read_text())
    if set(before) != set(CHANGES) or any(
        before[n] != digest(save / n) for n in CHANGES
    ):
        raise RuntimeError("Damaged backup")
    for n in CHANGES:
        if before[n] is not None:
            put(root / n, (save / n).read_bytes())
        elif (root / n).exists():
            (root / n).unlink()


def reload():
    subprocess.run([APP / "MacOS/Squirrel", "--reload"], check=True, timeout=120)


def commit(d, version):
    save = STATE / "backups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup(ROOT, save)
    put(save / "installed.json", json.dumps(installed(STATE)))
    try:
        for n in CHANGES:
            if digest(ROOT / n) != digest(d / n):
                put(ROOT / n, (d / n).read_bytes())
        put(save / "after.json", json.dumps(snapshot(ROOT)))
        # Squirrel returns before the asynchronous compilation has finished.
        expected = {
            n: digest(d / "build" / n)
            for n in ("rime_ice_local.table.bin", "melt_eng_local.table.bin")
        }
        reload()
        for i in range(180):
            if (
                compiled(ROOT)
                and all(digest(ROOT / "build" / n) == v for n, v in expected.items())
                and translator_order(ROOT) == translator_order(d)
            ):
                break
            time.sleep(1)
        else:
            raise RuntimeError("Reload timeout")
        record(ROOT, STATE, version)
        put(STATE / "current", str(save))
    except Exception:
        restore(ROOT, save)
        put(STATE / "installed.json", (save / "installed.json").read_bytes())
        reload()
        raise


def verified_package(folder):
    checks = json.loads((folder / "checksums.json").read_text())
    if set(checks) != set(FILES) or not all(
        digest(folder / n) == checks[n] for n in FILES
    ):
        raise ValueError("Package checksum mismatch")
    files = local(folder)
    verify(files)
    return files


def persist_self():
    src = Path(__file__).resolve()
    dst = STATE / "mac.py"
    if src != dst.resolve():
        put(dst, src.read_bytes())


def fetch_version():
    try:
        out = subprocess.check_output(
            [
                "/usr/bin/curl",
                "--proto",
                "=https",
                "--proto-redir",
                "=https",
                "-fsSL",
                "--max-time",
                "15",
                "https://raw.githubusercontent.com/" + REPO + "/stable/VERSION",
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return out if re.fullmatch(r"v[0-9.]+", out) else ""
    except Exception:
        return ""


def row_count(path):
    if not path.is_file():
        return 0
    text = path.read_text(encoding="utf-8-sig")
    body = text.split("\n...\n", 1)[1] if "\n...\n" in text else text
    return sum(1 for l in body.splitlines() if "\t" in l and not l.startswith("#"))


def status():
    print("本机版本：" + (installed(STATE).get("version") or "未记录"))
    print("远程稳定版：" + (fetch_version() or "暂不可达"))
    cur = STATE / "current"
    backup_name = Path(cur.read_text().strip()).name if cur.is_file() else "无"
    print(f"中文扩展 jy_cn：{row_count(ROOT / 'cn_dicts/jy_cn.dict.yaml'):,} 条")
    print(f"英文扩展 jy_en：{row_count(ROOT / 'en_dicts/jy_en.dict.yaml'):,} 条")
    print(f"中英混输 jy_mix：{row_count(ROOT / 'en_dicts/jy_mix.txt'):,} 条")
    print(f"技术缩写 jy_tech：{row_count(ROOT / 'en_dicts/jy_tech.txt'):,} 条")
    print(f"编译校验：{'正常' if compiled(ROOT) else '待部署/异常'}")
    print(f"持久化脚本：{'已就绪' if (STATE / 'mac.py').is_file() else '未保存'}")
    print(f"最近备份：{backup_name}")


def doctor(root=ROOT, state=STATE):
    """Read-only health check for a Mac Rime Ice + Jianyan profile. Never mutates files."""
    errors = []
    warnings = []

    def ok(msg):
        print("[OK] " + msg)

    def warn(msg):
        warnings.append(msg)
        print("[WARN] " + msg)

    def err(msg):
        errors.append(msg)
        print("[ERR] " + msg)

    def tables_of(path):
        if not path.is_file():
            return None
        return re.findall(
            r"(?m)^\s*-\s*([a-zA-Z0-9_/]+)", path.read_text(encoding="utf-8-sig")
        )

    # 1. Flat wrapper dicts (librime does not recursively expand nested import_tables).
    ice_wrap = tables_of(root / "rime_ice_local.dict.yaml")
    if ice_wrap is None:
        err("缺少 rime_ice_local.dict.yaml 外壳词典")
    elif not {"cn_dicts/8105", "cn_dicts/base", "cn_dicts/jy_cn"} <= set(ice_wrap):
        err("rime_ice_local.dict.yaml 未直接展开基础表或未挂载 cn_dicts/jy_cn")
    else:
        ok(f"rime_ice_local.dict.yaml 外壳正常（挂载 {len(ice_wrap)} 张表）")

    eng_wrap = tables_of(root / "melt_eng_local.dict.yaml")
    if eng_wrap is None:
        err("缺少 melt_eng_local.dict.yaml 外壳词典")
    elif (
        "melt_eng" in eng_wrap
        or "en_dicts/en" not in eng_wrap
        or "en_dicts/jy_en" not in eng_wrap
    ):
        err("melt_eng_local.dict.yaml 存在嵌套引用或缺少 en_dicts/en / en_dicts/jy_en")
    else:
        ok(f"melt_eng_local.dict.yaml 外壳正常（挂载 {len(eng_wrap)} 张表）")

    # 2. User dict and sync configuration (omit absolute home path for safe sharing).
    cfg_path = root / "rime_ice.custom.yaml"
    cfg_text = cfg_path.read_text(encoding="utf-8-sig") if cfg_path.is_file() else ""
    if re.search(r'(?m)^\s*translator/user_dict:\s*"?rime_ice"?\s*(?:#.*)?$', cfg_text):
        ok("translator/user_dict 已锁定为 rime_ice")
    else:
        err("rime_ice.custom.yaml 未锁定 translator/user_dict: rime_ice")

    inst_path = root / "installation.yaml"
    if inst_path.is_file():
        m = re.search(
            r'(?m)^sync_dir:\s*"?([^"\n]+)"?\s*$',
            inst_path.read_text(encoding="utf-8-sig"),
        )
        if m:
            exists = Path(m.group(1)).expanduser().is_dir()
            ok(f"sync_dir 已配置（目录{'存在' if exists else '暂不可达'}）")
        else:
            ok("sync_dir 使用默认位置")

    # 3. Compiled schema translator order & jy_tech / jy_mix deduplication.
    if compiled(root):
        order = translator_order(root)
        mix_i = order.index("table_translator@jy_mix")
        gc_i = (
            order.index("lua_translator@*force_gc")
            if "lua_translator@*force_gc" in order
            else -1
        )
        if gc_i != -1 and mix_i < gc_i:
            ok("jy_mix 槽位正常（位于 force_gc 之前）")
        else:
            err("jy_mix 未正确位于 force_gc 之前")
    else:
        err("build/rime_ice.schema.yaml 编译校验未通过，请重新部署鼠须管")

    def row_set(path):
        if not path.is_file():
            return set()
        return {
            r
            for r in path.read_text(encoding="utf-8-sig").splitlines()
            if "\t" in r and not r.startswith("#")
        }

    tech_rows = row_set(root / "en_dicts/jy_tech.txt")
    mix_rows = row_set(root / "en_dicts/jy_mix.txt")
    overlap = tech_rows & mix_rows
    if not tech_rows or not mix_rows:
        err("jy_tech 或 jy_mix 文件缺失或无数据")
    elif overlap:
        err(f"jy_tech.txt 与 jy_mix.txt 存在 {len(overlap)} 条重复")
    else:
        ok(f"jy_tech（{len(tech_rows)} 条）与 jy_mix（{len(mix_rows):,} 条）无重叠")

    # 4. Compiled table binaries & staleness.
    ice_bin = root / "build/rime_ice_local.table.bin"
    eng_bin = root / "build/melt_eng_local.table.bin"
    if not ice_bin.is_file() or ice_bin.stat().st_size < 10 * 1024 * 1024:
        err("build/rime_ice_local.table.bin 缺失或体积异常（< 10 MiB）")
    elif not eng_bin.is_file():
        err("build/melt_eng_local.table.bin 缺失")
    else:
        stamp = installed(state)
        if stamp:
            for n, sha in stamp["files"].items():
                if digest(root / n) != sha:
                    warn("安装后内容有变化，请核对 " + n)
            for n, sha in stamp["compiled"].items():
                if digest(root / n) != sha:
                    warn("编译内容已改变，请核对 " + n)
            for n, sha in stamp.get("private", {}).items():
                if sha and not (root / n).is_file():
                    err("此前存在的个人文件已缺失 " + n)
        else:
            warn("暂无安装记录，无法核对历史摘要")
        ok(
            f"中文表 {ice_bin.stat().st_size / 1048576:.1f} MiB，英文表 {eng_bin.stat().st_size / 1048576:.1f} MiB"
        )
    for n in CHANGES[:3]:
        if not (root / n).is_file() or not row_count(root / n):
            err("必需词表缺失或为空 " + n)
    for name in ("jy_private", "user_local"):
        key = "cn_dicts/" + name
        exists = (root / (key + ".dict.yaml")).is_file()
        if exists != (key in (ice_wrap or [])):
            err("私人词表和挂载状态不符 " + key)
        if exists and (ice_wrap or []).count(key) != 1:
            err("私人词表需要且仅需挂载一次 " + key)
    if (
        ice_wrap
        and "rime_ice" in ice_wrap
        and not (root / "rime_ice.dict.yaml").is_file()
    ):
        err("缺少基础词典")
    # 5. Local private dicts.
    private_found = []
    for rel in PRIVATE:
        p = root / rel
        if p.is_file():
            private_found.append(f"{Path(rel).name}({row_count(p):,})")
    ok("本机私人词库：" + ("、".join(private_found) if private_found else "未配置"))

    # 6. Persisted script & latest backup.
    cur = state / "current"
    backup_name = Path(cur.read_text().strip()).name if cur.is_file() else "无"
    if (state / "mac.py").is_file():
        ok(f"持久化脚本已就绪（最近备份：{backup_name}）")
    else:
        warn(f"尚未持久化 mac.py（最近备份：{backup_name}）")

    print(f"结论：{len(errors)} 个错误，{len(warnings)} 个提醒")
    return not errors


def main():
    os.umask(0o077)
    operation = sys.argv[1] if len(sys.argv) > 1 else "help"
    if operation not in ("install", "check", "update", "status", "doctor", "rollback"):
        sys.exit(
            "mac.py install [folder] | check [folder] | update | status | doctor | rollback"
        )
    if operation == "status":
        status()
        return
    if operation == "doctor":
        sys.exit(0 if doctor() else 1)
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "lock").open("w") as lock, tempfile.TemporaryDirectory() as z:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if operation == "rollback":
            if not (STATE / "current").is_file():
                sys.exit("没有可回退的安装记录。")
            save = Path((STATE / "current").read_text())
            if snapshot(ROOT) != json.loads((save / "after.json").read_text()):
                sys.exit("Local files changed, review backup first")
            restore(ROOT, save)
            prior = save / "installed.json"
            put(
                STATE / "installed.json",
                prior.read_bytes() if prior.exists() else b"{}",
            )
            (STATE / "current").unlink()
            reload()
            print("已恢复上次安装前的文件，鼠须管正在重新部署。")
            return
        tmp = Path(z)
        folder = (
            Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent
        )
        if operation == "check" and folder == STATE and len(sys.argv) == 2:
            profile = tmp / "profile"
            stage(profile)
            checkstage(profile)
            if not doctor(ROOT, STATE):
                sys.exit(1)
            print("本机词表可隔离编译。")
            return
        vf = folder / "VERSION"
        ver = (
            fetch_version()
            if operation == "update"
            else (vf.read_text().strip() if vf.is_file() else "")
        )
        if operation == "update" and not ver:
            raise ValueError("远程版本暂不可用")
        if ver and not re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", ver):
            raise ValueError("Invalid version")
        files = (
            download(tmp, ver) if operation == "update" else verified_package(folder)
        )
        old = snapshot(ROOT)
        d = tmp / "profile"
        stage(d)
        integrate(d, files)
        print("正在隔离编译并验证…", flush=True)
        checkstage(d)
        if operation == "check":
            print("隔离验证通过。")
            return
        if snapshot(ROOT) != old or any(
            digest(ROOT / n) != digest(d / n) for n in PRIVATE
        ):
            raise RuntimeError("本机文件已变动，请重新运行。")
        if (
            snapshot(d) == old
            and compiled(ROOT)
            and all(digest(d / n) == digest(ROOT / n) for n in BINS)
            and translator_order(d) == translator_order(ROOT)
        ):
            record(ROOT, STATE, ver)
            persist_self()
            print(f"本机词表与部署已核验 {ver}")
            return
        commit(d, ver)
        persist_self()
        backup_name = Path((STATE / "current").read_text().strip()).name
        if ver:
            print(f"已更新至 {ver} 并部署完成。\n备份：{backup_name}")
        else:
            print(f"已部署完成。\n备份：{backup_name}")


if __name__ == "__main__":
    main()

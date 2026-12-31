"""Mac data-only updater for a Rime Ice profile. No network upload or remote code."""

import datetime
import fcntl
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

APP = Path("/Library/Input Methods/Squirrel.app/Contents")
ROOT = Path.home() / "Library/Rime"
STATE = Path.home() / "Library/Application Support/Jianyan"
LABEL = "org.rime.jianyan.update"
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
            "jy_mix.tsv": "[一-鿿a-zA-Z0-9 .+_&'-]{2,60}\\t[a-z][a-z0-9]+",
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

    words = {w for w, *_ in rows("cn_dicts/user_local.dict.yaml")}
    codes = {
        k.lower().strip()
        for name in ("custom_phrase.txt", "en_dicts/cn_en_local.txt")
        for w, k, *_ in rows(name)
    }
    # A user's explicit phrase or mixed code wins. Pinned candidates still need a source.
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
    for name, file in zip(CHANGES[:3], FILES):
        body = files[file]
        if file.endswith("tsv"):
            body = "# Rime table\n#@/db_name\tjy_mix.txt\n#@/db_type\ttabledb\n" + body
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
                "melt_eng/dictionary": "melt_eng_local",
            },
        ),
        (CHANGES[6], {"translator/dictionary": "melt_eng_local"}),
    ]:
        f = d / name
        s = f.read_text() if f.exists() else "patch:\n"
        if not re.search(r"^patch:\s*$", s, re.M):
            raise ValueError(name)
        for k, v in settings.items():
            if k + ":" in s:
                if not re.search(re.escape(k) + r":\s*" + v + r"\b", s):
                    raise ValueError("Conflicting customization " + k)
            else:
                s += "\n  " + k + ": " + v + "\n"
        if name == CHANGES[5] and "table_translator@jy_mix" not in s:
            if "engine/translators/+" in s:
                raise ValueError("Conflicting translator patch")
            s += """
  # 简言拼音 · 精确匹配中英混输
  "engine/translators/+":
    - table_translator@jy_mix
  jy_mix:
    dictionary: ""
    user_dict: en_dicts/jy_mix
    db_class: stabledb
    enable_completion: false
    enable_sentence: false
    initial_quality: 1.15
"""
        if name == CHANGES[5]:
            s = correction_patch(s)
            if tech and "table_translator@jy_tech" not in s:
                if "engine/translators/@before 1" in s:
                    raise ValueError("Conflicting translator order")
                s += """
  # 简言拼音 · 仅完整技术缩写
  "engine/translators/@before 1": table_translator@jy_tech
  jy_tech:
    dictionary: ""
    user_dict: en_dicts/jy_tech
    db_class: stabledb
    enable_completion: false
    enable_sentence: false
    initial_quality: 9
"""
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


def download(tmp):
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

    url = "https://raw.githubusercontent.com/" + REPO + "/stable/mac/"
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


def compiled(d):
    p = d / "build/rime_ice.schema.yaml"
    return (
        p.exists()
        and "table_translator@jy_mix" in p.read_text()
        and all(
            (d / "build" / (n + ".table.bin")).exists()
            for n in ["rime_ice_local", "melt_eng_local"]
        )
    )


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def snapshot(d):
    return {n: digest(d / n) for n in CHANGES}


def backup(root, save):
    put(save / "before.json", json.dumps(snapshot(root)))
    for n in CHANGES:
        if (root / n).is_file():
            put(save / n, (root / n).read_bytes())


def restore(root, save):
    before = json.loads((save / "before.json").read_text())
    for n in CHANGES:
        if before[n] is not None:
            if digest(save / n) != before[n]:
                raise RuntimeError("Damaged backup")
            put(root / n, (save / n).read_bytes())
        elif (root / n).exists():
            (root / n).unlink()


def reload():
    subprocess.run([APP / "MacOS/Squirrel", "--reload"], check=True, timeout=120)


def idle():
    out = subprocess.check_output(["/usr/sbin/ioreg", "-c", "IOHIDSystem"], text=True)
    m = re.search(r'"HIDIdleTime" = (\d+)', out)
    return bool(m and int(m[1]) > 90000000000)


def commit(d):
    save = STATE / "backups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup(ROOT, save)
    try:
        for n in CHANGES:
            if digest(ROOT / n) != digest(d / n):
                put(ROOT / n, (d / n).read_bytes())
        put(save / "after.json", json.dumps(snapshot(ROOT)))
        stamp = time.time() - 1
        reload()
        for i in range(90):
            if (
                compiled(ROOT)
                and (ROOT / "build/rime_ice.schema.yaml").stat().st_mtime >= stamp
            ):
                break
            time.sleep(1)
        else:
            raise RuntimeError("Reload timeout")
        put(STATE / "current", str(save))
    except Exception:
        restore(ROOT, save)
        reload()
        raise


def schedule():
    agent = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
    script = STATE / "update.py"
    put(script, Path(__file__).read_bytes())
    spec = dict(
        Label=LABEL,
        ProgramArguments=["/usr/bin/python3", str(script), "auto"],
        StartInterval=3600,
        StandardOutPath=str(STATE / "update.log"),
        StandardErrorPath=str(STATE / "update.log"),
        RunAtLoad=False,
    )
    put(agent, plistlib.dumps(spec))
    domain = "gui/" + str(os.getuid())
    subprocess.run(
        ["launchctl", "bootout", domain + "/" + LABEL], stderr=subprocess.DEVNULL
    )
    subprocess.run(["launchctl", "bootstrap", domain, agent], check=True)


def main():
    os.umask(0o077)
    if sys.flags.optimize:
        raise RuntimeError("run without -O")
    operation = sys.argv[1] if len(sys.argv) > 1 else "help"
    if operation not in ["auto", "install", "check", "rollback", "pause"]:
        sys.exit("mac.py install | check | pause | rollback")
    STATE.mkdir(parents=True, exist_ok=True)
    lock = open(STATE / "lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if operation in ["pause", "rollback"]:
        put(STATE / "paused", "1")
        if operation == "rollback":
            save = Path((STATE / "current").read_text())
            if snapshot(ROOT) != json.loads((save / "after.json").read_text()):
                sys.exit("Local files changed, review backup first")
            restore(ROOT, save)
            reload()
        return
    last = STATE / "checked"
    if operation == "auto" and not compiled(ROOT):
        return
    if operation == "auto" and (
        (STATE / "paused").exists()
        or (last.exists() and time.time() - last.stat().st_mtime < 7 * 86400)
        or not idle()
    ):
        return
    print(datetime.datetime.now(), operation, flush=True)
    with tempfile.TemporaryDirectory() as z:
        tmp = Path(z)
        d = tmp / "profile"
        files = download(tmp)
        verify(files)
        old = snapshot(ROOT)
        stage(d)
        integrate(d, files)
        if snapshot(d) != old or operation == "check":
            checkstage(d)
            if operation == "check":
                print("Offline validation passed")
                return
            if snapshot(ROOT) != old:
                raise RuntimeError("Files changed")
            if operation == "auto" and not idle():
                return
            commit(d)
        put(last, datetime.datetime.now().isoformat())
        if operation == "install":
            schedule()
            if (STATE / "paused").exists():
                (STATE / "paused").unlink()
    print("OK")


if __name__ == "__main__":
    main()

import re
import subprocess
import tarfile
import zipfile
from pathlib import Path

from sources import C

R = Path.cwd()
O = R / "out"
H = O / "hare"
B = R / "build"
B.mkdir(exist_ok=True)
app = C / "pkg/Payload/Squirrel.app/Contents"


def runtime():
    if not app.exists():
        subprocess.run(
            ["pkgutil", "--expand-full", C / "squirrel.pkg", C / "pkg"], check=True
        )
    lib = app / "Frameworks"
    plugins = lib / "rime-plugins"
    subprocess.run(
        [
            "cc",
            "-I",
            C,
            "scripts/engine.c",
            lib / "librime.1.dylib",
            plugins / "librime-lua.dylib",
            plugins / "librime-octagram.dylib",
            "-Wl,-rpath," + str(lib),
            "-Wl,-rpath," + str(plugins),
            "-o",
            B / "engine",
        ],
        check=True,
    )


def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s if isinstance(s, bytes) else s.encode())


def base(d, hare=True):
    # Only these pinned distribution files are executable by Rime.
    keep = {
        "LICENSE",
        "default.yaml",
        "melt_eng.dict.yaml",
        "melt_eng.schema.yaml",
        "rime_ice.schema.yaml",
        "rime_ice.dict.yaml",
        "symbols_caps_v.yaml",
        "symbols_v.yaml",
        "radical_pinyin.dict.yaml",
        "radical_pinyin.schema.yaml",
        "en_dicts/cn_en.txt",
        "en_dicts/en.dict.yaml",
        "en_dicts/en_ext.dict.yaml",
    }
    keep.update(
        "cn_dicts/" + n + ".dict.yaml"
        for n in ["8105", "base", "ext", "others", "tencent"]
    )
    with tarfile.open(C / "ice.tar.gz") as tf:
        for f in tf:
            k = f.name.partition("/")[2]
            if (
                f.isfile()
                and ".." not in k
                and (k in keep or k.startswith(("lua/", "opencc/")))
            ):
                write(d / k, tf.extractfile(f).read())
    if hare:
        with zipfile.ZipFile(C / "hare.zip") as z:
            for f in z.namelist():
                k = f.partition("/")[2]
                if k in keep or k in {
                    "rime_ice.custom.yaml",
                    "melt_eng.custom.yaml",
                    "t9.schema.yaml",
                    "radical_pinyin.custom.yaml",
                    "hare_spoken.dict.yaml",
                    "lua/force_gc.lua",
                    "lua/hare_aux.lua",
                    "README.txt",
                }:
                    write(d / k, z.read(f))
    p = d / "default.yaml"
    write(
        p,
        re.sub(
            r"(?ms)^schema_list:.*?(?=^# 菜单)",
            "schema_list:\n  - schema: rime_ice\n"
            + ("  - schema: t9\n" if hare else "")
            + "\n",
            p.read_text(),
        ),
    )


def mac_base(d):
    base(d, False)
    for n in ("8105", "base", "ext", "tencent", "others"):
        src = "cn" if n == "ext" else n
        write(d / f"cn_dicts/{n}.dict.yaml", (C / ("live_" + src)).read_bytes())
    write(d / "en_dicts/cn_en.txt", (C / "live_mix").read_bytes())
    write(d / "en_dicts/en_ext.dict.yaml", (C / "live_en").read_bytes())


def timed(tag, command):
    return ["/usr/bin/time", "-l", "-o", B / (tag + ".time"), *command]


def measure(tag):
    s = (B / (tag + ".time")).read_text()
    return {
        "seconds": float(s.split()[0]),
        "peak_mib": round(
            int(re.search(r"(\d+)\s+maximum resident set size", s)[1]) / 1048576, 2
        ),
    }


def deploy(d):
    (d / "build").mkdir(exist_ok=True)
    with (B / (d.name + ".deploy.log")).open("w") as log:
        subprocess.run(
            timed(
                d.name + ".deploy",
                [app / "MacOS/rime_deployer", "--build", d, d, d / "build"],
            ),
            cwd=d,
            check=True,
            stdout=log,
            stderr=log,
        )
    assert (d / "build/rime_ice.schema.yaml").exists()


def query(d, schema, keys, step=False, metric=None, engine=None):
    keys = list(dict.fromkeys(keys))
    with (B / (d.name + "." + schema + ".log")).open("a") as log:
        args = [engine or B / "engine", schema] + (["step"] if step else [])
        out = subprocess.run(
            timed(metric, args) if metric else args,
            cwd=d,
            stderr=log,
            stdout=subprocess.PIPE,
            input="\n".join(keys) + "\n",
            text=True,
            check=True,
        )
    lines = [line.split("\t") for line in out.stdout.splitlines()]
    assert len(lines) == len(keys)
    return {a[0]: a[1:] for a in lines}


if __name__ == "__main__":
    runtime()
    p = B / "stock"
    base(p)
    deploy(p)
    print(query(p, "t9", ["96426494253", "9495", "chatgpt"], True))
    print(query(p, "rime_ice", ["nihao", "github", "rengongzhineng"], True))

"""Resolve immutable refs before downloading. No external code from floating branches."""

import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

C = Path(os.getenv("C", ".cache")).absolute()
C.mkdir(exist_ok=True, parents=True)
ICE = "31ab2d1b4d0b12e94ec7346d9994998c4b02ff25"
repos = dict(
    ice="iDvel/rime-ice",
    ninan="2ouf3i/rime-hotwords-dict",
    aime="zoolapp/aime-dicts",
    frost="gaboolic/rime-frost",
    wan="amzxyz/rime-wanxiang",
    essay="rime/rime-essay",
    ling="github-linguist/linguist",
)
MODEL = "wanxiang-lts-zh-hans.gram"
HARE_MODEL = "wanxiang-hare.gram"
TEST_ONLY_MODELS = {MODEL, HARE_MODEL}
pins = {
    # Observed HTTPS payload (not the differing digest in Hare's README).
    # Test-only data. Never auto-accept a changed payload.
    HARE_MODEL: (
        "https://hareime.com/downloads/grammar/" + HARE_MODEL,
        "1bd3db7b8fd2dc89f8f51c391265b370da12b5aef575d60596ce5eedfce4a4bf",
    ),
    "rime117.tar.bz2": (
        "https://github.com/rime/librime/releases/download/1.17.0/rime-33e7814-macOS-universal.tar.bz2",
        "11d8dc663c6ec06d5ccb6111ba664a9e7b631b703ac6acd07cffbac664021850",
    ),
    MODEL: (
        "https://github.com/amzxyz/rime-wanxiang-data/releases/download/LTS/" + MODEL,
        "f524299e34277883f36068ec2cd036bac91d16656c39f66279c91408aa0a742b",
    ),
    "ice.tar.gz": (
        "https://codeload.github.com/iDvel/rime-ice/tar.gz/" + ICE,
        "41e038550e3bde430b87855ea1f1c477422d6b557e7d1886e1297fc9d6168a52",
    ),
    "hare.zip": (
        "https://hareime.com/downloads/hare-rime-ice-changes.zip",
        "4c870ecab5c84298d924ed7e46d9277b0710da63801739f35f15fd64acc0f703",
    ),
    "squirrel.pkg": (
        "https://github.com/rime/squirrel/releases/download/1.1.2/Squirrel-1.1.2.pkg",
        "614746013212937623d5bbab9901e9c43d1ec937aa32307d6b6092a05e308287",
    ),
    "rime_api.h": (
        "https://raw.githubusercontent.com/rime/librime/1.17.0/src/rime_api.h",
        "6eb5629162c44761e7b878f1b122f464de5c8685bd3cd5ac1e8519badc6d6424",
    ),
}


def api(s):
    return json.loads(subprocess.check_output(["gh", "api", "repos/" + s]))


def resolve():
    with cf.ThreadPoolExecutor(5) as e:
        refs = dict(
            zip(repos, e.map(lambda s: api(s + "/commits/HEAD")["sha"], repos.values()))
        )
    assert all(re.fullmatch("[0-9a-f]{40}", s) for s in refs.values())
    refs["dict"] = next(
        r["tag_name"]
        for r in api(repos["ninan"] + "/releases?per_page=50")
        if not r["prerelease"] and re.fullmatch("dict-[a-f0-9]+", r["tag_name"])
    )
    refs["post"] = dt.date.today().isoformat()[:7]
    refs["base"] = ICE
    refs["builder"] = os.getenv("GITHUB_SHA", "local")
    return refs


def fetch(refs):
    jobs = dict(pins)

    def raw(k, r, p):
        jobs[k] = (
            "https://raw.githubusercontent.com/" + repos[r] + "/" + refs[r] + "/" + p,
            None,
        )

    for k in ("jichu", "duoyin", "mixed"):
        raw(k, "wan", "dicts/" + k + ".dict.yaml")
    for k in ("hotwords", "hotwords_auto"):
        jobs[k] = (
            "https://github.com/"
            + repos["ninan"]
            + "/releases/download/"
            + refs["dict"]
            + "/"
            + k
            + ".dict.yaml",
            None,
        )
    raw("chat", "ninan", "dict/t9-chat-words.txt")
    raw("daily", "ninan", "dict/everyday-phrases.txt")
    raw("notice", "ninan", "NOTICE.md")
    for k in (
        "ai-companies-products",
        "ai-terms-dev-tools",
        "internet-brands-platforms",
    ):
        raw(k, "aime", "feeds/" + k + ".txt")
    raw("frost", "frost", "cn_dicts_cell/exthot.dict.yaml")
    raw("essay", "essay", "essay.txt")
    raw("languages", "ling", "lib/linguist/languages.yml")
    raw("l-license", "ling", "LICENSE")
    raw("w-license", "wan", "LICENSE")
    raw("e-license", "essay", "LICENSE")
    raw("live_cn", "ice", "cn_dicts/ext.dict.yaml")
    for name in ("8105", "base", "others", "tencent"):
        raw("live_" + name, "ice", "cn_dicts/" + name + ".dict.yaml")
    raw("live_mix", "ice", "en_dicts/cn_en.txt")
    raw("live_en", "ice", "en_dicts/en_ext.dict.yaml")
    jobs["post.zip"] = (
        "https://www.post.japanpost.jp/service/search/zipcode/download/utf/zip/utf_ken_all.zip",
        None,
    )

    def one(pair):
        key, (url, expected) = pair
        target = C / key
        info = C / (key + ".url")
        if not (
            target.exists()
            and (
                expected
                or (
                    info.exists()
                    and info.read_text()
                    == url + str(refs["post"] if key == "post.zip" else "")
                )
            )
        ):
            with tempfile.NamedTemporaryFile(dir=C, delete=False) as tmp:
                subprocess.run(
                    [
                        "curl",
                        "--proto",
                        "=https",
                        "--proto-redir",
                        "=https",
                        "--retry",
                        "3",
                        "--max-time",
                        "200",
                        "-fLsS",
                        url,
                        "-o",
                        tmp.name,
                    ],
                    check=True,
                )
            assert (
                20
                < Path(tmp.name).stat().st_size
                < (500000000 if key == MODEL else 105000000)
            ), key
            with open(tmp.name, "rb") as stream:
                new_sha = hashlib.file_digest(stream, "sha256").hexdigest()
            if expected and new_sha != expected:
                allow_drift = key in TEST_ONLY_MODELS and (
                    os.getenv("GITHUB_EVENT_NAME") == "schedule"
                    or os.getenv("ALLOW_MODEL_DRIFT") == "true"
                )
                Path(tmp.name).unlink(missing_ok=True)
                if allow_drift:
                    print(
                        f"::warning::{key} SHA-256 drifted (expected {expected}, got {new_sha}); skipping test-only model.",
                        flush=True,
                    )
                    target.unlink(missing_ok=True)
                    info.unlink(missing_ok=True)
                    return (
                        key,
                        dict(url=url, sha256=new_sha, skipped="upstream_model_drift"),
                    )
                raise ValueError(
                    f"{key}: expected {expected}, got {new_sha}. Review pinned assets per README before release."
                )
            Path(tmp.name).replace(target)
            info.write_text(url + str(refs["post"] if key == "post.zip" else ""))
        with target.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if expected and sha != expected:
            allow_drift = key in TEST_ONLY_MODELS and (
                os.getenv("GITHUB_EVENT_NAME") == "schedule"
                or os.getenv("ALLOW_MODEL_DRIFT") == "true"
            )
            if allow_drift:
                print(
                    f"::warning::{key} SHA-256 drifted (expected {expected}, got {sha}); skipping test-only model.",
                    flush=True,
                )
                target.unlink(missing_ok=True)
                info.unlink(missing_ok=True)
                return (
                    key,
                    dict(url=url, sha256=sha, skipped="upstream_model_drift"),
                )
            raise ValueError(
                f"{key}: expected {expected}, got {sha}. Review pinned assets per README before release."
            )
        print(key, target.stat().st_size, flush=True)
        return (key, dict(url=url, sha256=sha))

    with cf.ThreadPoolExecutor(5) as e:
        files = dict(e.map(one, jobs.items()))
    skipped = sorted(k for k, v in files.items() if v.get("skipped"))
    (C / "skipped_models.json").write_text(json.dumps(skipped, indent=2))
    (C / "sources.json").write_text(
        json.dumps(dict(refs=refs, files=files), indent=2, sort_keys=True)
    )


if __name__ == "__main__":
    if "fetch" in sys.argv:
        fetch(json.loads((C / "refs.json").read_text()))
    else:
        (C / "refs.json").write_text(json.dumps(resolve(), sort_keys=True, indent=2))

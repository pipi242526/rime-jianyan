import json
import shutil
from pathlib import Path

from runtime import B, H, deploy, query, write


def stage(name="phone", grammar=False):
    d = B / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(H, d)
    if grammar:
        (d / "wanxiang-lts-zh-hans.gram").symlink_to(
            Path.home() / "Library/Rime/wanxiang-lts-zh-hans.gram"
        )
        write(
            d / "hare_grammar.yaml",
            "patch:\n  grammar:\n    language: wanxiang-lts-zh-hans\n    collocation_max_length: 5\n    collocation_min_length: 2\n  translator/contextual_suggestions: true\n",
        )
    deploy(d)
    return d


if __name__ == "__main__":
    d = stage()
    a = json.loads((B / "alias.json").read_text())
    for s in ["t9", "rime_ice"]:
        keys = (
            [r[1] for r in a.values()] + ["9935", "6946", "9495", "929326"]
            if s == "t9"
            else []
        )
        q = query(
            d,
            s,
            keys
            + [
                "nihao",
                "github",
                "chatgpt",
                "openai",
                "docker",
                "aizhushou",
                "githubcangku",
                "wifimima",
                "apijiekou",
                "iphoneshouji",
                "dockerbushu",
                "macosxitong",
                "ipdizhi",
            ],
            True,
        )
        for k, v in q.items():
            print(s, k, " ".join(v[:5]))

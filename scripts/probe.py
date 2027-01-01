import json
import shutil

from runtime import B, H, deploy, query, write
from sources import C, MODEL, pins
import hashlib


def stage(
    name="phone",
    grammar=False,
    reference=False,
    deployer=deploy,
    model_file=MODEL,
    source=H,
):
    d = B / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(source, d)
    if grammar:
        model = C / model_file
        with model.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == pins[model_file][1]
        (d / model_file).symlink_to(model)
        write(
            d / "hare_grammar.yaml",
            f"patch:\n  grammar:\n    language: {model.stem}\n    collocation_max_length: 5\n    collocation_min_length: 2\n  translator/contextual_suggestions: true\n",
        )
    if reference:
        assert grammar
        shutil.copyfile("tests/wanxiang-t9.yaml", d / "t9.custom.yaml")
    deployer(d)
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

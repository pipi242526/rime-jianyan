import shutil

import mac
from runtime import B, O, mac_base, deploy, query


def create(d):
    if d.exists():
        shutil.rmtree(d)
    mac_base(d)


def mac_lab():
    d = B / "desktop"
    create(d)
    files = mac.local(O / "mac")
    # Synthetic local overrides must win without being exported or changing the source files.
    from tempfile import TemporaryDirectory
    from pathlib import Path

    with TemporaryDirectory() as tmp:
        local = Path(tmp)
        mac.put(local / "custom_phrase.txt", "私有短语\tmcp\t999\n")
        mac.put(local / "en_dicts/cn_en_local.txt", "自定义\tgithubcang\n")
        mac.put(local / "cn_dicts/user_local.dict.yaml", "早呀\tzao ya\t800\n")
        filtered = mac.personal(local, files)
        assert "MCP\tmcp\n" not in filtered["jy_mix.tsv"]
        assert "GitHub仓库\tgithubcang\n" not in filtered["jy_mix.tsv"]
        assert "早呀\t" not in filtered["jy_cn.dict.yaml"]
        assert "MCP\tmcp\n" in files["jy_mix.tsv"]
        assert (
            mac.correction_patch('patch:\n  "speller/algebra/+": []\n')
            == 'patch:\n  "speller/algebra/+": []\n'
        )
    mac.backup(d, B / "restore")
    orig = mac.snapshot(d)
    mac.integrate(d, files)
    new = mac.snapshot(d)
    mac.integrate(d, files)
    assert mac.snapshot(d) == new
    mac.restore(d, B / "restore")
    assert mac.snapshot(d) == orig
    mac.integrate(d, files)
    deploy(d)
    assert mac.compiled(d)
    return d


if __name__ == "__main__":
    d = mac_lab()
    print(
        query(
            d,
            "rime_ice",
            [
                "nihao",
                "github",
                "chatgpt",
                "githubcangku",
                "aizhushou",
                "ipdizhi",
                "dockerbushu",
            ],
            True,
        )
    )

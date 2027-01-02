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
    schema = (d / "rime_ice.schema.yaml").read_text()
    settings = {"translator/dictionary": "rime_ice_local"}
    tail = "other:\n  tracker: true\n...\n"
    example = (
        'patch: # patch\n  # engine/translators/+ table_translator@jy_mix\n  "speller/algebra/+": []\n'
        + tail
    )
    patched = mac.patch_config(example, settings, schema, True)
    assert (
        patched.endswith(tail)
        and "  jy_mix:" in patched
        and "简言全拼纠错" not in patched
    )
    assert mac.patch_config(patched, settings, schema, True) == patched
    for bad in [
        "patch: {}\n",
        "patch:\npatch:\n",
        "patch:\n  translator/dictionary: other\n",
        "patch:\n  translator:\n    dictionary: other\n",
    ]:
        try:
            mac.patch_config(bad, settings, schema)
        except ValueError:
            pass
        else:
            raise AssertionError("Conflicting YAML accepted")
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
    assert not (d / "build/rime_ice.table.bin").exists()
    tech_rows = {
        r
        for r in (d / "en_dicts/jy_tech.txt").read_text().splitlines()
        if "\t" in r and not r.startswith("#")
    }
    mix_rows = {
        r
        for r in (d / "en_dicts/jy_mix.txt").read_text().splitlines()
        if "\t" in r and not r.startswith("#")
    }
    assert tech_rows and not (tech_rows & mix_rows)
    compiled = (d / "build/rime_ice.schema.yaml").read_text()
    order = mac.translator_order(d)
    assert (
        order[order.index("table_translator@jy_mix") + 1] == "lua_translator@*force_gc"
    )
    assert "comment_format:" in compiled.split("\njy_mix:\n")[1].split("db_class:")[0]
    assert "comment_format:" in compiled.split("\njy_tech:\n")[1].split("db_class:")[0]
    assert callable(mac.status) and callable(mac.fetch_version)
    assert mac.doctor(d, B / "doctor-state") is True
    with TemporaryDirectory() as broken:
        bd = Path(broken)
        shutil.copytree(d, bd, dirs_exist_ok=True)
        mac.put(
            bd / "melt_eng_local.dict.yaml",
            '---\nname: melt_eng_local\nversion: "1"\nimport_tables:\n  - melt_eng\n...\n',
        )
        assert mac.doctor(bd, B / "doctor-state") is False
    from contextlib import redirect_stdout
    from io import StringIO

    with TemporaryDirectory() as broken:
        bd = Path(broken) / "copy"
        st = Path(broken) / "state"
        shutil.copytree(d, bd)
        private = bd / "cn_dicts/jy_private.dict.yaml"
        mac.put(private, "早呀\tzao ya\t300\n")
        assert "早呀\t" not in mac.personal(bd, files)["jy_cn.dict.yaml"]
        wrapper = bd / "rime_ice_local.dict.yaml"
        clean = wrapper.read_text()

        def diagnose():
            capture = StringIO()
            with redirect_stdout(capture):
                result = mac.doctor(bd, st)
            return result, capture.getvalue()

        assert not diagnose()[0]
        mac.put(
            wrapper,
            clean.replace(
                "  - cn_dicts/jy_cn", "  - cn_dicts/jy_private\n  - cn_dicts/jy_cn"
            ),
        )
        mac.record(bd, st, "v1.0")
        assert diagnose()[0]
        mix = bd / "en_dicts/jy_mix.txt"
        mix.touch()
        assert "安装后内容" not in diagnose()[1]
        orig = mix.read_bytes()
        mac.put(mix, orig + b"\n")
        assert "安装后内容" in diagnose()[1]
        mix.unlink()
        assert not diagnose()[0]
        mac.put(mix, orig)
        mac.put(wrapper, clean)
        assert not diagnose()[0]
        before = mac.snapshot(bd)
        mac.backup(bd, st / "backup")
        mac.put(mix, b"changed")
        mac.put(st / "backup" / mac.CHANGES[7], b"broken")
        try:
            mac.restore(bd, st / "backup")
        except RuntimeError:
            assert mix.read_bytes() == b"changed"
        else:
            raise AssertionError("accepted a corrupted backup")
        assert before != mac.snapshot(bd)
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

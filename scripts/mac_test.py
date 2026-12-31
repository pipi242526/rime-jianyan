import shutil

import mac
from runtime import B, O, base, deploy, query


def create(d):
    if d.exists():
        shutil.rmtree(d)
    base(d, False)


def mac_lab():
    d = B / "desktop"
    create(d)
    files = mac.local(O / "mac")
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

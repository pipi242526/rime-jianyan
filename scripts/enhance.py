"""Public vocabulary only. Keep phone digit codes separate from letter codes."""

import re
from collections import defaultdict
from pathlib import Path

CN = "ling yi er san si wu liu qi ba jiu".split()
EN = "zero one two three four five six seven eight nine".split()


def spell(s, alphabet):
    return "".join(alphabet[int(c)] for c in s)


def spoken(s):
    if len(s) != 2 or s[0] == "0":
        return spell(s, CN)
    return (
        ("" if s[0] == "1" else CN[int(s[0])])
        + "shi"
        + ("" if s[1] == "0" else CN[int(s[1])])
    )


def versions(w, k):
    # The upstream code compresses 4.1 to 41. Read decimal boundaries from the display name.
    numbers = re.findall(r"[0-9]+(?:\.[0-9]+)*", w)
    if not numbers or [n.replace(".", "") for n in numbers] != re.findall("[0-9]+", k):
        return []
    if not re.fullmatch(r"[一-鿿a-zA-Z0-9 .+_&'-]{2,60}", w) or not re.fullmatch(
        "[a-z][a-z0-9]*", k
    ):
        return []
    codes = []
    for sep, read, alphabet in [
        ("", False, CN),
        ("dian", True, CN),
        ("point", False, EN),
    ]:
        if alphabet == EN and re.search("[一-鿿]", w):
            continue
        parts = iter(numbers)

        def replace(_):
            a, *b = next(parts).split(".")
            return (spoken(a) if read else spell(a, alphabet)) + "".join(
                sep + spell(n, alphabet) for n in b
            )

        code = re.sub("[0-9]+", replace, k)
        if 4 <= len(code) <= 60 and code not in codes:
            codes.append(code)
    return codes


def letters(lines, existing):
    exact = [(w, w.lower()) for w in Path("data/technical.txt").read_text().split()]
    occupied = {k for _, k in existing + exact}
    choices = defaultdict(set)
    for w, k, *_ in lines("data/mixed.tsv"):
        for n in (1, 2) if len(k) <= 9 else (2,):
            n = {"dockerbushu": 3, "macosxitong": 4}.get(k, n)
            if len(k) - n >= 6 and k[:-n] not in occupied:
                choices[k[:-n]].add(w)
    prefixes = [
        (next(iter(words)), k) for k, words in choices.items() if len(words) == 1
    ]
    return exact, prefixes

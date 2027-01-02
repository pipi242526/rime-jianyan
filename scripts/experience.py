"""Public input experiments. No logs, user data or Rime profile are exported."""

import json
import statistics
import subprocess

from runtime import B, H, measure, query, timed, write


def hybrid(words, index, py, num):
    for word in words:
        parts = py(word).split()
        keys = [v[0] for v in parts]
        keys[index] = parts[index]
        yield word, num("".join(keys))


def evaluate(group, answers, py, num):
    # Include only cases with an attainable full-code baseline. One tap selects a
    # candidate, and one extra action opens positions 4–8. Count every backspace.
    n = base = actual = 0
    hits = [0, 0, 0]
    for word, code in group:
        full = num(py(word))
        options = answers[code]
        for i, limit in enumerate((1, 3, 8)):
            hits[i] += word in options[:limit]
        if word not in answers[full]:
            continue
        n += 1
        cost = len(full) + 1 + int(word not in answers[full][:3])
        base += cost
        if word in options:
            actual += len(code) + 1 + int(word not in options[:3])
        else:
            actual += len(code) * 2 + cost
    return dict(
        samples=len(group),
        top=hits,
        eligible=n,
        full=base,
        attempt=actual,
        net_pct=round(100 * (1 - actual / base), 1) if base else None,
    )


def benchmark(d, binary, schema, keys):
    name = d.name + "-" + schema
    samples = []
    for i in range(3):
        run = subprocess.run(
            timed(name, [binary, schema, "bench"]),
            cwd=d,
            input="\n".join(keys) + "\n",
            text=True,
            capture_output=True,
            check=True,
        )
        assert "loading gram db:" in run.stderr
        ms = [float(v) for v in run.stdout.splitlines()]
        assert len(ms) == sum(map(len, keys))
        samples.append(
            dict(
                p50_ms=statistics.median(ms),
                p95_ms=statistics.quantiles(ms, n=100)[94],
                peak_mib=measure(name)["peak_mib"],
                total_ms=sum(ms),
            )
        )
    return {k: round(statistics.median(v[k] for v in samples), 3) for k in samples[0]}


def ranks(d, binary):
    main = json.loads((B / "chat.json").read_text())
    alt = json.loads((B / "alternates.json").read_text())
    # Rank each published code once, in one session with learning disabled by non-commit.
    rows = {}
    keys = sorted(main)
    for i in range(0, len(keys), 4000):
        answers = query(d, "t9", keys[i : i + 4000], engine=binary)
        for key, options in answers.items():
            words = [main[key][0]] + ([alt[key]] if key in alt else [])
            rows[key] = [options.index(w) + 1 if w in options else 0 for w in words]
    assert set(rows) == set(main)
    assert all(v[0] == 1 for v in rows.values()), [k for k in rows if rows[k][0] != 1][
        :8
    ]
    assert all(len(v) == 1 or 1 < v[1] <= 3 for v in rows.values())
    write(B / "ranks.json", json.dumps(rows))
    return dict(primary=len(rows), alternates=len(alt))

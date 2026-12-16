"""Run testset.csv through one or both engines, one call at a time, and write results/.

    python benchmark.py [encoder] [vega]

Also rewrites the part of README.md between the METRICS markers.
"""
import csv
import json
import platform
import statistics as st
import sys

import decider
from decider import HERE, TIERS

LABEL = {"encoder": "Encoder", "vega": "Vega"}


def run(engine, rows):
    decider.load(engine)
    calls = []
    for i, row in enumerate(rows, 1):
        d = decider.decide(row["text"], engine)
        calls.append({"text": row["text"], "expected": row["tier"], "got": d["tier"],
                      "tier_ok": d["tier"] == row["tier"],
                      "confidence": round(d["probabilities"][d["tier"]], 4),
                      "stakes_expected": row["high_stakes"] == "true",
                      "stakes_p": round(d["high_stakes"], 4),
                      "stakes_ok": (d["high_stakes"] >= 0.5) == (row["high_stakes"] == "true"),
                      "ms": d["decision_ms"]})
        print("%s %d/%d %s" % (engine, i, len(rows), calls[-1]["ms"]), flush=True)
    ms = sorted(c["ms"] for c in calls)
    n = len(calls)

    def conf(ok):
        picked = [c["confidence"] for c in calls if c["tier_ok"] is ok]
        return round(st.mean(picked), 3) if picked else None
    flagged = [c for c in calls if c["stakes_p"] >= 0.5]
    risky = [c for c in calls if c["stakes_expected"]]
    summary = {
        "calls": n,
        "tier_accuracy": sum(c["tier_ok"] for c in calls) / n,
        "too_small": sum(TIERS.index(c["got"]) < TIERS.index(c["expected"]) for c in calls),
        "too_big": sum(TIERS.index(c["got"]) > TIERS.index(c["expected"]) for c in calls),
        "stakes_accuracy": sum(c["stakes_ok"] for c in calls) / n,
        "stakes_caught": sum(c["stakes_ok"] for c in risky), "stakes_total": len(risky),
        "stakes_false_alarms": sum(not c["stakes_expected"] for c in flagged),
        "confidence_right": conf(True), "confidence_wrong": conf(False),
        "ms_median": st.median(ms), "ms_p95": ms[min(n - 1, int(0.95 * n))],
        "ms_min": ms[0], "ms_max": ms[-1],
        "confusion": {e: {g: sum(c["expected"] == e and c["got"] == g for c in calls) for g in TIERS}
                      for e in TIERS},
        "cpu": platform.processor(),
    }
    (HERE / "results" / (engine + ".json")).write_text(
        json.dumps({"summary": summary, "calls": calls}, indent=1), encoding="utf8")


def report():
    data = {e: json.loads((HERE / "results" / (e + ".json")).read_text(encoding="utf8"))
            for e in LABEL if (HERE / "results" / (e + ".json")).exists()}
    S = {e: d["summary"] for e, d in data.items()}

    def table(head, rows):
        return "\n".join("| " + " | ".join(map(str, r)) + " |"
                         for r in [head, ["---"] * len(head)] + rows)

    def line(name, f):
        return [name] + [f(s) for s in S.values()]
    out = ["### Summary", "", table(["Measure"] + [LABEL[e] for e in S], [
        line("Right tier", lambda s: "%.1f%% (%d of %d)" % (100 * s["tier_accuracy"], round(s["tier_accuracy"] * s["calls"]), s["calls"])),
        line("Picked too small a model", lambda s: s["too_small"]),
        line("Picked too big a model", lambda s: s["too_big"]),
        line("High stakes called correctly", lambda s: "%.1f%%" % (100 * s["stakes_accuracy"])),
        line("High-stakes requests caught", lambda s: "%d of %d" % (s["stakes_caught"], s["stakes_total"])),
        line("False high-stakes alarms", lambda s: s["stakes_false_alarms"]),
        line("Mean confidence when right", lambda s: s["confidence_right"]),
        line("Mean confidence when wrong", lambda s: s["confidence_wrong"]),
        line("Median latency", lambda s: "%.0f ms" % s["ms_median"]),
        line("95th percentile latency", lambda s: "%.0f ms" % s["ms_p95"]),
        line("Fastest / slowest call", lambda s: "%.0f / %.0f ms" % (s["ms_min"], s["ms_max"])),
    ]), ""]
    for e, s in S.items():
        out += ["### Where %s sends each tier" % LABEL[e], "",
                table(["Should be"] + ["sent to " + t for t in TIERS],
                      [[t] + [s["confusion"][t][g] for g in TIERS] for t in TIERS]), ""]
    head = ["#", "Request", "Should be"]
    for e in data:
        head += [LABEL[e] + " said", "Right", "ms"]
    rows = []
    for i, first in enumerate(next(iter(data.values()))["calls"]):
        text = first["text"] if len(first["text"]) <= 70 else first["text"][:67] + "..."
        r = [i + 1, text.replace("|", "\\|"), first["expected"]]
        for d in data.values():
            c = d["calls"][i]
            r += ["%s (%.2f)" % (c["got"], c["confidence"]), "yes" if c["tier_ok"] else "**no**", "%.0f" % c["ms"]]
        rows.append(r)
    out += ["### Every call", "", "The number in brackets is the confidence in the tier it picked.", "", table(head, rows)]
    readme = HERE / "README.md"
    text = readme.read_text(encoding="utf8")
    a, b = "<!-- METRICS:START -->", "<!-- METRICS:END -->"
    readme.write_text(text[:text.index(a) + len(a)] + "\n\n" + "\n".join(out) + "\n\n" + text[text.index(b):],
                      encoding="utf8")


if __name__ == "__main__":
    with open(HERE / "testset.csv", encoding="utf8", newline="") as f:
        testset = list(csv.DictReader(f))
    for name in sys.argv[1:] or list(LABEL):
        run(name, testset)
    report()

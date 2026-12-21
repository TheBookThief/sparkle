#!/usr/bin/env python3
"""Assemble sparkle/data/quotes.json from the drafted batches and the fact-check verdicts.

tools/quotes/batchN.json    drafted quotes
tools/quotes/verdictN.json  per-index verdicts: confirmed | corrected (text/source/year override) | reject
tools/quotes/recheck4.json results (verdictR4.json, keyed by orig_index) override verdict4 for batch 4
Only confirmed/corrected entries ship, with verified=true. Rejected ones are logged to tools/quotes/dropped.json.
"""
import json
from pathlib import Path

Q = Path(__file__).parent / "quotes"
OUT = Path(__file__).parent.parent / "sparkle" / "data" / "quotes.json"


def main():
    shipped, dropped = [], []
    for batch in sorted(Q.glob("batch*.json")):
        n = batch.stem[5:]
        verdict_file = Q / f"verdict{n}.json"
        if not verdict_file.exists():
            continue
        entries = json.loads(batch.read_text())
        verdicts = {v["i"]: v for v in json.loads(verdict_file.read_text())}
        recheck = Q / f"verdictR{n}.json"
        if recheck.exists():
            for v in json.loads(recheck.read_text()):
                verdicts[v["orig_index"]] = {**verdicts.get(v["orig_index"], {}), **v, "i": v["orig_index"]}
        for i, q in enumerate(entries):
            v = verdicts.get(i)
            if not v or v["verdict"] == "reject":
                dropped.append({"batch": n, "text": q["text"], "author": q["author"]})
                continue
            out = dict(q)
            for k in ("text", "source", "year"):
                if k in v:
                    out[k] = v[k]
            out["verified"] = True
            shipped.append(out)
    seen, final = set(), []
    for q in shipped:                                    # de-duplicate by text
        if q["text"] not in seen:
            seen.add(q["text"]); final.append(q)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(final, indent=1, ensure_ascii=False) + "\n")
    (Q / "dropped.json").write_text(json.dumps(dropped, indent=1, ensure_ascii=False) + "\n")
    sci = sum(q["field"] == "science" for q in final)
    print(f"shipped {len(final)} ({sci} science = {sci / max(1, len(final)):.0%}), dropped {len(dropped)}")


if __name__ == "__main__":
    main()

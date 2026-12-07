"""Summarize results/*.jsonl into the tables for the slides.

    python harness/score.py                        # reads results/, writes results/summary.md
    python harness/score.py results_r3_zeroshot    # any other results folder
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORDER = ["qwen-1.5b-base", "qwen-1.5b-instruct", "gpt-oss-20b", "gpt-oss-120b"]


def pct(xs) -> str:
    xs = list(xs)
    return f"{100 * sum(xs) / len(xs):.0f}% ({sum(xs)}/{len(xs)})" if xs else "–"


def main():
    res_dir = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "results")
    runs = {}
    for p in sorted(res_dir.glob("*.jsonl")):
        recs = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        if recs:
            runs[p.stem] = recs
    names = [n for n in ORDER if n in runs] + [n for n in runs if n not in ORDER]
    out = []

    out.append("## Derivation: first try vs. with repair (up to 3 rounds)\n")
    out.append("| Model | Elaborates (1st) | Elaborates (repair) | Operator acc. (1st) | Operator acc. (repair) | Exact (repair) | Mean rounds |")
    out.append("|---|---|---|---|---|---|---|")
    for n in names:
        d = [r for r in runs[n] if r["task"] == "derive"]
        rounds = [r["rounds_used"] for r in d if r["final_ok"]]
        out.append(f"| {n} | {pct(r['first_ok'] for r in d)} | {pct(r['final_ok'] for r in d)} | "
                   f"{pct(r['first_operator_correct'] for r in d)} | {pct(r['final_operator_correct'] for r in d)} | "
                   f"{pct(r['final_exact'] for r in d)} | {sum(rounds) / len(rounds):.2f} |" if rounds else
                   f"| {n} | {pct(r['first_ok'] for r in d)} | {pct(r['final_ok'] for r in d)} | – | – | – | – |")

    out.append("\n## Familiar vs. made-up words (operator accuracy, with repair)\n")
    out.append("| Model | Familiar | Made-up | No-shift controls (no spurious shift) |")
    out.append("|---|---|---|---|")
    for n in names:
        d = [r for r in runs[n] if r["task"] == "derive"]
        ctrl = [r for r in d if r["control"]]
        out.append(f"| {n} | {pct(r['final_operator_correct'] for r in d if r['kind'] == 'familiar')} | "
                   f"{pct(r['final_operator_correct'] for r in d if r['kind'] == 'nonce')} | "
                   f"{pct(r['final_operator_correct'] for r in ctrl)} |")

    if not any(r["task"] == "entail" for n in names for r in runs[n]):
        names_e = []
    else:
        names_e = names
        out.append("\n## Entailment (model judges directly; not in the plan)\n")
        out.append("| Model | Accuracy | Familiar | Made-up | Unparseable answers |")
        out.append("|---|---|---|---|---|")
    for n in names_e:
        e = [r for r in runs[n] if r["task"] == "entail"]
        out.append(f"| {n} | {pct(r['correct'] for r in e)} | "
                   f"{pct(r['correct'] for r in e if r['kind'] == 'familiar')} | "
                   f"{pct(r['correct'] for r in e if r['kind'] == 'nonce')} | "
                   f"{sum(r['pred'] is None for r in e)} |")

    out.append("\n## Failure categories (all failed attempts)\n")
    cats = sorted({a["category"] for n in names for r in runs[n] if r["task"] == "derive"
                   for a in r["attempts"] if a["category"]})
    out.append("| Model | " + " | ".join(cats) + " |")
    out.append("|---|" + "---|" * len(cats))
    for n in names:
        c = Counter(a["category"] for r in runs[n] if r["task"] == "derive" for a in r["attempts"] if a["category"])
        out.append(f"| {n} | " + " | ".join(str(c.get(k, 0)) for k in cats) + " |")

    out.append("\n## Who wrote the shift: model explicitly vs. inserted by Lean's coercions\n")
    out.append("| Model | Items with a gold shift that elaborated | Model wrote the shift itself |")
    out.append("|---|---|---|")
    for n in names:
        d = [r for r in runs[n] if r["task"] == "derive" and r["gold_shifts"] and r["final_ok"]]
        out.append(f"| {n} | {len(d)} | {pct(bool(r['explicit_shifts']) for r in d)} |")

    text = "\n".join(out) + "\n"
    (res_dir / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

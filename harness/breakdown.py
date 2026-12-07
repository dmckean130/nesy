"""Break results down by operator, by few-shot frame match and by item author,
side by side for several results folders (one folder per few-shot condition).

    python harness/breakdown.py results_r3_zeroshot results_r3_fewshot4
    python harness/breakdown.py results_r3_zeroshot results_r3_fewshot4 --out breakdown_r3.md
    python harness/breakdown.py results_r2 results_r3_zeroshot --common   # same items only

"Frame-matched" items share their whole gold frame with one example in
items/fewshot.jsonl once content words are masked (e.g. "I have a beer" vs. the
"I have a whiskey" example). Cells show operator accuracy, first try -> with repair.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OPS = ("massify", "package", "iterate", "telicize")


def read_jsonl(p: Path) -> list:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def frame(gold: str) -> str:
    toks = re.findall(r"\(|\)|\w+", gold)
    return " ".join(t if t in "()" or t in OPS or "_" in t or t == "art" else "X" for t in toks)


def operator_of(gold: str) -> str:
    found = sorted(t for t in re.findall(r"\w+", gold) if t in OPS)
    return "+".join(found) or "none (control)"


def cell(recs: list) -> str:
    if not recs:
        return "–"
    n = len(recs)
    a = sum(r["first_operator_correct"] for r in recs)
    b = sum(r["final_operator_correct"] for r in recs)
    return f"{100 * a / n:.0f}% -> {100 * b / n:.0f}% (n={n})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+", help="results folders to compare")
    ap.add_argument("--items", default=str(ROOT / "items" / "items.jsonl"))
    ap.add_argument("--fewshot", default=str(ROOT / "items" / "fewshot.jsonl"),
                    help="examples whose frames count as 'matched' (default: the all-4 file)")
    ap.add_argument("--out", default=None, help="also write the tables to this markdown file")
    ap.add_argument("--common", action="store_true",
                    help="keep only items (same id and same gold term) that every folder has for that model")
    args = ap.parse_args()

    items = {it["id"]: it for it in read_jsonl(Path(args.items))}
    shot_frames = {frame(ex["gold"]) for ex in read_jsonl(Path(args.fewshot))}

    def tag(rec):
        it = items.get(rec["item_id"], {})
        gold = rec["gold"]
        return {"all": "all items", "operator": operator_of(gold),
                "frame": "frame-matched" if frame(gold) in shot_frames else "unmatched",
                "author": it.get("author", "?")}

    # cols[(dir, model)] -> list of derive records
    cols = {}
    for d in args.dirs:
        for p in sorted((ROOT / d).glob("*.jsonl")):
            recs = [r for r in read_jsonl(p) if r.get("task") == "derive"]
            if recs:
                cols[(d, p.stem)] = recs
    if not cols:
        raise SystemExit("No results found in those folders.")
    if args.common:
        for model in {m for _, m in cols}:
            keysets = [{(r["item_id"], r["gold"]) for r in recs} for (d, m), recs in cols.items() if m == model]
            shared = set.intersection(*keysets)
            for (d, m) in cols:
                if m == model:
                    cols[(d, m)] = [r for r in cols[(d, m)] if (r["item_id"], r["gold"]) in shared]

    head = "| | " + " | ".join(f"{m} ({d})" for d, m in cols) + " |"
    rule = "|---|" + "---|" * len(cols)
    out = ["Operator accuracy, first try -> with repair.\n"]
    for key, title in [("all", "Overall"), ("operator", "By operator"), ("frame", "By few-shot frame match"),
                       ("author", "By item author")]:
        groups = defaultdict(lambda: defaultdict(list))
        for c, recs in cols.items():
            for r in recs:
                groups[tag(r)[key]][c].append(r)
        out += [f"\n## {title}\n", head, rule]
        for g in sorted(groups):
            out.append(f"| {g} | " + " | ".join(cell(groups[g][c]) for c in cols) + " |")

    text = "\n".join(out) + "\n"
    print(text)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
"""Run the experiment for one model.

    python harness/run.py --model gpt-oss-120b
    python harness/run.py --model qwen-1.5b-instruct --limit 3     # quick test

For each item: derivation with up to --rounds repair rounds (attempt 1 alone is the
'first try' condition, so both conditions come from one run). The LLM entailment
judgment is off by default (dropped per Maria's feedback); --entail turns it on. Every prompt, answer and Lean result is logged
to results/<model>.jsonl. Re-running skips items already in that file.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import checker  # noqa: E402
import models  # noqa: E402
import prompts  # noqa: E402


def read_jsonl(path: Path) -> list:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def parse_yes_no(text: str) -> bool | None:
    t = (text or "").strip().lower()
    for word in t.replace(".", " ").replace(",", " ").split():
        if word in ("yes", "no"):
            return word == "yes"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(models.MODELS))
    ap.add_argument("--items", default=str(ROOT / "items" / "items.jsonl"))
    ap.add_argument("--fewshot", default=str(ROOT / "items" / "fewshot.jsonl"))
    ap.add_argument("--rounds", type=int, default=3, help="repair rounds after the first try")
    ap.add_argument("--reasoning-effort", default="low", choices=["low", "medium", "high"])
    ap.add_argument("--feedback", default="category", choices=["category", "full"],
                    help="what the repair loop sends back on a Lean failure: the failure type only "
                         "(default) or Lean's full error message")
    ap.add_argument("--limit", type=int, default=None, help="only the first N items (testing)")
    ap.add_argument("--out", default="results",
                    help="folder for the results file (use one folder per few-shot condition)")
    ap.add_argument("--entail", action="store_true",
                    help="also ask the model to judge entailment (dropped from the plan; off by default)")
    args = ap.parse_args()

    items = read_jsonl(Path(args.items))[: args.limit]
    fewshot = read_jsonl(Path(args.fewshot))
    lexicon = checker.load_lexicon(ROOT)
    lex_text = lexicon.describe()

    suffix = "" if args.feedback == "category" else "-fullfeedback"
    out_path = ROOT / args.out / f"{args.model}{suffix}.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    done = {(r["task"], r["item_id"]) for r in read_jsonl(out_path)}

    model = models.load(args.model, reasoning_effort=args.reasoning_effort)
    meta = {"model": args.model, "model_id": model.model_id, "settings": model.settings,
            "date": datetime.date.today().isoformat(), "max_repair_rounds": args.rounds,
            "feedback_mode": args.feedback,
            "fewshot_file": Path(args.fewshot).name, "n_fewshot": len(fewshot)}
    print(f"{args.model}: {len(items)} items -> {out_path}")

    with out_path.open("a", encoding="utf-8") as out:
        for n, item in enumerate(items, 1):
            if ("derive", item["id"]) not in done:
                rec = derive(item, model, lexicon, lex_text, fewshot, args.rounds, args.feedback)
                out.write(json.dumps({**meta, **rec}) + "\n")
                out.flush()
                status = "ok" if rec["final_ok"] else rec["attempts"][-1]["category"]
                print(f"[{n}/{len(items)}] {item['id']}: {status} after {len(rec['attempts'])} "
                      f"attempt(s); {rec['final_elaborated'] or rec['attempts'][-1]['term']}")
            if args.entail and item.get("hypothesis") and ("entail", item["id"]) not in done:
                msgs = prompts.entail_messages(item)
                raw = model.generate(msgs)
                pred = parse_yes_no(raw)
                out.write(json.dumps({**meta, "task": "entail", "item_id": item["id"],
                                      "kind": item.get("kind"), "control": item.get("control", False),
                                      "messages": msgs, "raw": raw, "pred": pred,
                                      "gold": item["entails"], "correct": pred == item["entails"]}) + "\n")
                out.flush()
                print(f"         entail: pred={pred} gold={item['entails']}")


def derive(item, model, lexicon, lex_text, fewshot, rounds, feedback="category") -> dict:
    msgs = prompts.derivation_messages(item, lex_text, fewshot)
    attempts = []
    for r in range(rounds + 1):
        raw = model.generate(msgs)
        res = checker.check(raw, item, lexicon, ROOT, feedback=feedback)
        attempts.append({"round": r, "messages": list(msgs), "raw": raw, "ok": res.ok,
                         "category": res.category, "feedback": res.feedback, "lean_message": res.lean_message,
                         "term": res.term,
                         "elaborated": res.elaborated})
        if res.ok:
            break
        msgs = msgs + [{"role": "assistant", "content": raw},
                       {"role": "user", "content": prompts.REPAIR.format(feedback=res.feedback)}]

    gold_shifts = checker.shifts_in(item["gold"])
    first, last = attempts[0], attempts[-1]

    def summary(a):
        shifts = checker.shifts_in(a["elaborated"]) if a["ok"] else None
        return {"ok": a["ok"], "shifts": shifts,
                "operator_correct": a["ok"] and sorted(shifts) == sorted(gold_shifts),
                "exact": a["ok"] and checker.normalize(a["elaborated"]) == checker.normalize(item["gold"])}

    f, l = summary(first), summary(last)
    return {"task": "derive", "item_id": item["id"], "base_id": item.get("base_id", item["id"]),
            "kind": item.get("kind", "familiar"), "control": item.get("control", False),
            "sentence": item["sentence"], "gold": item["gold"], "gold_shifts": gold_shifts,
            "attempts": attempts,
            "first_ok": f["ok"], "first_operator_correct": f["operator_correct"], "first_exact": f["exact"],
            "final_ok": l["ok"], "final_operator_correct": l["operator_correct"], "final_exact": l["exact"],
            "final_elaborated": last["elaborated"],
            "explicit_shifts": checker.shifts_in(last["term"]),  # shifts the model wrote itself
            "rounds_used": len(attempts) - 1}


if __name__ == "__main__":
    main()

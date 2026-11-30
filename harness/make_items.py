"""Build items/items.jsonl from items/base_items.jsonl and check every gold term.

    python harness/make_items.py

For each base item it writes the familiar version and, if the item has `swap`, a
made-up-word version: each swapped word gets a nonce name with the same type.
Then it runs every gold term through Lean and stops if any fails to elaborate or
if Lean changes it (gold terms must spell out their shifts explicitly).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import checker  # noqa: E402

NONCE = ["dax", "blick", "wug", "fep", "tove", "zib", "gorp", "mib", "lorp", "tulver",
         "nup", "glim", "prell", "vab", "snerg", "quell", "toma", "brisp", "chave", "plorn"]


def fix_articles(s: str) -> str:
    s = re.sub(r"\b([Aa])n (?=[^aeiouAEIOU\W])", r"\1 ", s)
    return re.sub(r"\b([Aa]) (?=[aeiouAEIOU])", r"\1n ", s)


def nonce_variant(item: dict, lexicon: checker.Lexicon, pool) -> dict:
    words = dict(item.get("words", {}))
    sentence, gold, hyp = item["sentence"], item["gold"], item.get("hypothesis")
    for lexeme, surface in item["swap"]:
        typ = words.pop(lexeme, None) or lexicon.words.get(lexeme)
        if not typ:
            raise SystemExit(f"{item['id']}: can't find a type for '{lexeme}'")
        new = next(pool)
        while new in lexicon.words or new in words:
            new = next(pool)
        suffix = surface[len(lexeme):] if surface.lower().startswith(lexeme.lower()) else ""
        words[new] = typ
        pat = re.compile(rf"\b{re.escape(surface)}\b", re.I)
        if not pat.search(sentence):
            raise SystemExit(f"{item['id']}: '{surface}' isn't in the sentence")
        sentence = fix_articles(pat.sub(new + suffix, sentence))
        if hyp:
            hyp = fix_articles(pat.sub(new + suffix, hyp))
        gold = re.sub(rf"\b{re.escape(lexeme)}\b", new, gold)
    out = {**item, "id": item["id"] + "_nonce", "base_id": item["id"], "kind": "nonce",
           "sentence": sentence, "gold": gold, "words": words}
    if hyp:
        out["hypothesis"] = hyp
    out.pop("swap", None)
    return out


def main():
    base = [json.loads(l) for l in (ROOT / "items" / "base_items.jsonl").read_text().splitlines()
            if l.strip() and not l.startswith("//")]
    lexicon = checker.load_lexicon(ROOT)
    pool = iter(NONCE * 20)
    items = []
    for it in base:
        fam = {k: v for k, v in it.items() if k != "swap"}
        fam.setdefault("words", {})
        fam.update(base_id=it["id"], kind="familiar")
        items.append(fam)
        if it.get("swap"):
            items.append(nonce_variant(it, lexicon, pool))

    ok = True
    fewshot = [json.loads(l) for l in (ROOT / "items" / "fewshot.jsonl").read_text().splitlines() if l.strip()]
    for it in fewshot + items:
        res = checker.run_lean(it["gold"], it, ROOT)
        if not res.ok:
            ok = False
            print(f"GOLD FAILS  {it['id']}: {it['gold']}\n    {res.feedback.splitlines()[0] if res.feedback else ''}")
        elif res.elaborated != checker.normalize(it["gold"]):
            ok = False
            print(f"GOLD CHANGED {it['id']}: {it['gold']}  ->  {res.elaborated}  (write the shift explicitly)")
    if not ok:
        raise SystemExit("Fix the items above, then rerun.")

    with (ROOT / "items" / "items.jsonl").open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it) + "\n")
    n_nonce = sum(i["kind"] == "nonce" for i in items)
    print(f"All gold terms elaborate. Wrote {len(items)} items ({len(items) - n_nonce} familiar, "
          f"{n_nonce} made-up-word) to items/items.jsonl")
    for it in items:
        print(f"  {it['id']:<14} {it['sentence']:<45} {it['gold']}")


if __name__ == "__main__":
    main()

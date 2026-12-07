# nesy
lean derivation checker

Claude wrote everything below this line.

## Experiment harness

Checks LLM-generated derivations against the coercion fragment (`nesy_sem_/CoercionSemantics.lean`) with Lean, with a repair loop that sends Lean's error back to the model.

**Setup (once):** `pip install -r requirements.txt`, put `GROQ_API_KEY=...` in `.env`, then run `lake build` (again after every change to the fragment).

**Items:** write base items in `items/base_items.jsonl`, one JSON object per line:

| Field | Meaning |
|---|---|
| `id` | unique id, e.g. `e03` |
| `sentence` | the English sentence |
| `words` | (optional) words not in the fragment, `{"name": "type"}` |
| `gold` | gold term, with every shift written explicitly |
| `swap` | (optional) `[["lexeme", "surface form"]]` to make a made-up-word version, e.g. `[["flash", "flashed"]]` |
| `control` | `true` for no-shift controls |
| `hypothesis`, `entails` | (optional) kept for later symbolic entailment checking |
| `author` | who wrote the item; the starter items marked `claude-example` were written by Claude and must be replaced or disclosed |

**Glosses:** end a declaration line in the fragment with `-- en: "a/an"` and the prompt's lexicon shows that gloss next to the word.

Then `python harness/make_items.py` builds `items/items.jsonl` and checks that every gold term elaborates.

**Run:**

```bash
python harness/run.py --model gpt-oss-120b --limit 2   # smoke test
python harness/run.py --model gpt-oss-120b
python harness/run.py --model gpt-oss-20b
python harness/run.py --model qwen-1.5b-instruct
python harness/run.py --model qwen-1.5b-base
python harness/score.py                                # tables -> results/summary.md
```

**Repair feedback:** by default a Lean failure is reported to the model only as its category (type error / syntax error), because Lean's own message shows the term after coercion and would leak shifts. `--feedback full` sends Lean's full message instead (results go to `results/<model>-fullfeedback.jsonl`). Lean's message is always logged as `lean_message`.

The LLM entailment judgment is off by default (dropped per midpoint feedback); `--entail` turns it on.

Each run logs every prompt, raw answer and Lean result to `results/<model>.jsonl` (with model ID, temperature 0, reasoning effort and date). Re-running skips finished items; delete the file to start over. Attempt 1 of each item is the first-try condition; the final attempt (up to 3 repair rounds) is the repair condition.

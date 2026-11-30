"""Prompts. Everything the model sees is built here, and run.py logs every message sent."""
from __future__ import annotations

SYSTEM = """You translate English sentences into terms of a small typed logic, written in Lean 4 syntax.

The logic has sorts for count entities, mass entities, telic events and atelic events. Every word
has a type, listed below. A term is built only by applying words to each other, with parentheses
for grouping, e.g. `f (g x) y`. The whole term must have type Prop.

When a word's type doesn't fit where the sentence puts it, the sentence involves a coercion.
Repair the mismatch by applying one of these operators:
  massify  : (count -> Prop) -> (mass -> Prop)      a count noun used as mass ('apple on your shirt')
  package  : (mass -> Prop) -> (count -> Prop)      a mass noun used as count ('a beer' = a portion)
  iterate  : (telic -> Prop) -> (atelic -> Prop)    a telic verb repeated over a stretch of time
  telicize : (atelic -> Prop) -> (telic -> Prop)    an atelic verb given an endpoint
Use an operator only when the types require it.

Lexicon:
{lexicon}

Answer with exactly one line:
TERM: <term>"""

USER = """Sentence: {sentence}
{words}"""

REPAIR = """Lean rejected that term:

{feedback}

Give a corrected answer, again as one line: TERM: <term>"""

ENTAIL_SYSTEM = "You judge whether one English sentence entails another. Answer with one word: yes or no."

ENTAIL_USER = """Premise: {premise}
Hypothesis: {hypothesis}
Does the premise entail the hypothesis? Answer yes or no."""


def word_lines(words: dict) -> str:
    if not words:
        return "Extra words for this sentence: none"
    return "Extra words for this sentence:\n" + "\n".join(f"  {w} : {t}" for w, t in words.items())


def derivation_messages(item: dict, lexicon_text: str, fewshot: list) -> list:
    msgs = [{"role": "system", "content": SYSTEM.format(lexicon=lexicon_text)}]
    for ex in fewshot:
        msgs.append({"role": "user", "content": USER.format(sentence=ex["sentence"],
                                                           words=word_lines(ex.get("words", {})))})
        msgs.append({"role": "assistant", "content": f"TERM: {ex['gold']}"})
    msgs.append({"role": "user", "content": USER.format(sentence=item["sentence"],
                                                       words=word_lines(item.get("words", {})))})
    return msgs


def entail_messages(item: dict) -> list:
    return [{"role": "system", "content": ENTAIL_SYSTEM},
            {"role": "user", "content": ENTAIL_USER.format(premise=item["sentence"],
                                                          hypothesis=item["hypothesis"])}]


def flatten(messages: list) -> str:
    """Plain-text version of a chat for base (non-instruct) models: they continue the pattern."""
    out = []
    for m in messages:
        if m["role"] == "system":
            out.append(m["content"].strip() + "\n")
        elif m["role"] == "user":
            out.append("### Input\n" + m["content"].strip())
        else:
            out.append("### Answer\n" + m["content"].strip())
    return "\n\n".join(out) + "\n\n### Answer\n"

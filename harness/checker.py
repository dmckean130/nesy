"""Check a model's TERM against the coercion fragment with Lean.

Rebuilt from translator.py (10/29 chat), simplified for the final experiment:
the item supplies every word the model may use (fragment words + the item's own
`words`), so there are no LEX lines. Failure categories:

    format        no single 'TERM:' line in the answer
    syntax        TERM isn't just words, parentheses and spaces
    unknown_word  TERM uses a word that isn't in the lexicon or the item
    type_error    Lean rejected the term (the interesting category)
    lean_syntax   Lean couldn't parse the generated file
    timeout       Lean took too long

Python 3.9 compatible.
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

SHIFT_NAMES = ("massify", "package", "iterate", "telicize")
MODULE = "CoercionSemantics"
FRAGMENT = Path("nesy_sem_") / f"{MODULE}.lean"
# Helper relations the model shouldn't use directly.
EXCLUDE = ("mat_cons", "pack_cons", "iter_cons", "tel_cons")

IDENT = r"[A-Za-z_][A-Za-z0-9_']*"
LEAN_KEYWORDS = {
    "fun", "let", "have", "show", "from", "by", "do", "then", "else", "if", "match", "with",
    "at", "in", "Type", "Prop", "Sort", "def", "axiom", "theorem", "example", "instance",
    "where", "end", "namespace", "open", "import", "section", "variable", "universe",
    "structure", "class", "inductive", "abbrev", "opaque", "mutual", "return", "for", "deriving",
}


# ---------------------------------------------------------------------------- lexicon

@dataclass
class Lexicon:
    words: dict  # name -> type as written in the fragment
    sorts: set
    glosses: dict = field(default_factory=dict)  # name -> English gloss, from '-- en: ...'

    def describe(self) -> str:
        lines = ["Sorts: " + ", ".join(sorted(self.sorts))]
        for w, t in self.words.items():
            if w in self.sorts:
                continue
            g = self.glosses.get(w)
            lines.append(f"{w} : {t}" + (f"    -- {g}" if g else ""))
        return "\n".join(lines)


_DECL = re.compile(rf"^\s*(?:noncomputable\s+)?(?:axiom|def|opaque|abbrev)\s+({IDENT})(.*)$")


def load_lexicon(project_dir: str | Path, exclude=EXCLUDE) -> Lexicon:
    text = (Path(project_dir) / FRAGMENT).read_text(encoding="utf-8")
    text = re.sub(r"/-.*?-/", "", text, flags=re.S)
    words, sorts, glosses = {}, set(), {}
    for line in text.splitlines():
        gloss = re.search(r"--\s*en:\s*(.+?)\s*$", line)
        line = line.split("--", 1)[0]
        m = _DECL.match(line)
        if not m:
            continue
        if gloss:
            glosses[m[1]] = gloss[1]
        rest = m[2].split(":=", 1)[0].strip()
        typ = rest[1:].strip() if rest.startswith(":") else ""
        words[m[1]] = typ
        if typ == "Type":
            sorts.add(m[1])
    for name in exclude:
        words.pop(name, None)
    return Lexicon(words, sorts, glosses)


def shifts_in(term: str | None) -> list:
    """Shift operators in a term, left to right."""
    if not term:
        return []
    return [t for t in re.findall(IDENT, term) if t in SHIFT_NAMES]


def normalize(term: str | None) -> str:
    return re.sub(r"\s+", " ", term or "").replace("( ", "(").replace(" )", ")").strip()


# ---------------------------------------------------------------------------- parsing the answer

_TERM = re.compile(r"^TERM\s*:\s*(.*)$", re.I)


def extract_term(answer: str):
    """Return (term, error). Takes the last TERM line, ignoring markdown around it."""
    found = []
    for raw in (answer or "").splitlines():
        m = _TERM.match(raw.strip().lstrip("-*•`# ").replace("**", ""))
        if m:
            found.append(m[1].strip().strip("`*").strip().rstrip(".;").strip())
    found = [f for f in found if f]
    if not found:
        return None, "Answer with one line of the form 'TERM: <term>'."
    return found[-1], None


def _shape_error(tokens: list) -> str | None:
    depth = 0
    prev = None
    for t in tokens:
        if t == "(":
            depth += 1
        elif t == ")":
            depth -= 1
            if depth < 0:
                return "TERM has a ')' with no matching '('."
            if prev == "(":
                return "TERM has empty parentheses '()'."
        prev = t
    if depth:
        return "TERM has an unclosed '('."
    if not tokens:
        return "TERM is empty."
    return None


@dataclass
class Result:
    ok: bool
    category: str | None = None
    feedback: str | None = None
    term: str | None = None        # what the model wrote
    elaborated: str | None = None  # what Lean made of it (coercions filled in)
    lean_source: str | None = None
    lean_message: str | None = None  # Lean's full error, always logged, sent only in 'full' mode


# Feedback sent to the model in the default 'category' mode. Lean's own message is NOT sent,
# because its coercions rewrite the model's term (e.g. massify beer -> massify (package beer))
# and that would leak shifts the model didn't write.
CATEGORY_FEEDBACK = {
    "type_error": "Lean rejected the term: type error. Some word is applied to an argument of the wrong type.",
    "lean_syntax": "Lean rejected the term: syntax error. Lean couldn't parse it.",
    "timeout": "Lean rejected the term: it took too long to check.",
}


def check(answer: str, item: dict, lexicon: Lexicon, project_dir: str | Path,
          timeout: float = 60, feedback: str = "category") -> Result:
    """feedback: 'category' (default) sends only the failure type for Lean failures;
    'full' sends Lean's error message."""
    res = _check(answer, item, lexicon, project_dir, timeout)
    if not res.ok and res.lean_message is not None and feedback == "category":
        res.feedback = CATEGORY_FEEDBACK[res.category]
    return res


def _check(answer: str, item: dict, lexicon: Lexicon, project_dir: str | Path,
           timeout: float = 60) -> Result:
    term, err = extract_term(answer)
    if err:
        return Result(False, "format", err)
    tokens = re.findall(rf"{IDENT}|[()]|\S", term)
    bad = [t for t in tokens if not re.fullmatch(IDENT, t) and t not in "()"]
    if bad:
        return Result(False, "syntax", f"TERM can only contain words and parentheses; found '{bad[0]}'.",
                      term=term)
    err = _shape_error(tokens)
    if err:
        return Result(False, "syntax", err, term=term)
    kw = [t for t in tokens if t in LEAN_KEYWORDS]
    if kw:
        return Result(False, "syntax", f"'{kw[0]}' is Lean syntax; build the term only by applying "
                                        "words to each other.", term=term)
    item_words = item.get("words", {})
    known = set(lexicon.words) | set(item_words)
    unknown = sorted({t for t in tokens if t not in "()" and t not in known})
    if unknown:
        return Result(False, "unknown_word", f"Not in the lexicon: {', '.join(unknown)}. "
                                              "Use only the listed words.", term=term)
    term = normalize(" ".join(tokens))
    return run_lean(term, item, project_dir, timeout)


def run_lean(term: str, item: dict, project_dir: str | Path, timeout: float = 60) -> Result:
    project_dir = Path(project_dir)
    ns = "Item_" + re.sub(r"\W", "_", str(item.get("id", "x")))
    lines = [f"import {MODULE}", "set_option autoImplicit false", "", f"namespace {ns}"]
    lines += [f"axiom {w} : {t}" for w, t in item.get("words", {}).items()]
    lines += [f"#check ({term} : Prop)", f"end {ns}"]
    source = "\n".join(lines) + "\n"
    check_line = len(lines) - 1  # 1-based line of #check

    with tempfile.NamedTemporaryFile("w", prefix="_check_", suffix=".lean", dir=project_dir,
                                     delete=False, encoding="utf-8") as f:
        f.write(source)
        path = Path(f.name)
    try:
        proc = subprocess.run(["lake", "env", "lean", "--json", path.name], cwd=project_dir,
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return Result(False, "timeout", "Lean took too long to check this term.", term, None, source,
                      lean_message="timeout")
    except FileNotFoundError:
        raise RuntimeError("`lake` isn't on PATH. Install Lean with elan (it puts lake on PATH).")
    finally:
        path.unlink(missing_ok=True)

    msgs = []
    for line in proc.stdout.splitlines():
        try:
            msgs.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    errors = [m for m in msgs if m.get("severity") == "error"]
    if any("unknown module prefix" in m["data"] or "object file" in m["data"]
           or f"unknown package" in m["data"] for m in errors):
        raise RuntimeError("The fragment isn't built. Run `lake build` in the nesy folder.\n"
                           + errors[0]["data"])
    if not msgs and proc.returncode != 0:
        raise RuntimeError("Lean failed to run:\n" + (proc.stderr or proc.stdout)[:2000])

    if errors:
        bad_axiom = [m for m in errors if m["pos"]["line"] < check_line]
        if bad_axiom:  # an item's own word type is malformed: that's a bug in the item, not the model
            raise RuntimeError(f"Item {item.get('id')} has a bad word type:\n{bad_axiom[0]['data']}")
        text = "\n\n".join(m["data"] for m in errors)
        cat = "lean_syntax" if any(("unexpected" in m["data"] or m["data"].startswith("expected"))
                                   for m in errors) else "type_error"
        return Result(False, cat, text, term, None, source, lean_message=text)

    info = [m for m in msgs if m.get("severity") == "information" and m["pos"]["line"] == check_line]
    elaborated = None
    if info:
        elaborated = normalize(re.sub(r"\s*:\s*Prop\s*$", "", info[0]["data"].strip()))
    return Result(True, None, None, term, elaborated, source)

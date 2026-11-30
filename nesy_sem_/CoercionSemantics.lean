/-### NEURO-SYMBOLIC NLP LEAN SEMANTICS
*author: David McKean*
for neuro-symbolic NLP final project. Fragment of English
semantics accounting for coercion (count ⇔ mass, event).
Used to type check derivations made by LLM. -/

-- Sorts: Nominal
axiom mass : Type
axiom count : Type
-- Sorts: Verbal
axiom telic : Type
axiom atelic : Type
-- Extra sort for non-nominal, non-verbal (e.g., PP)
axiom extra : Type

-- material constitution relation
axiom mat_cons : mass -> count -> Prop

-- package relation - coerced count noun is portion, not container
axiom pack_cons : count -> mass -> Prop

axiom iter_cons : atelic -> telic -> Prop
axiom tel_cons : telic -> atelic -> Prop

/-### LEXICON
(will be added to later):-/

-- 'you have some apple on your shirt'
axiom some_m : (mass -> Prop) -> (mass -> Prop) -> Prop -- en: "some"
axiom apple : count -> Prop -- en: "apple"
axiom on_shirt : mass -> Prop -- en: "on your shirt"

-- 'I have a beer'
axiom i_have_c : count -> Prop -- en: "I have ___"
axiom beer : mass -> Prop -- en: "beer"
def art : (count -> Prop) -> (count -> Prop) -> Prop := -- en: "a/an"
  fun(p₁ : count -> Prop) => fun (p₂ : count -> Prop)
  => ∃x:count, (p₁ x) ∧ (p₂ x)

-- 'it flashed for an hour'
axiom flash : telic -> Prop -- en: "flash"
axiom for_an_hour : (atelic -> Prop) -> Prop -- en: "for an hour"

-- 'I ran in an hour'
axiom run : atelic -> Prop -- en: "run"
axiom in_an_hour : (telic -> Prop) -> Prop -- en: "in an hour"

/- ## OPERATORS

four coercion operators:
- count -> mass ('massify')
- mass -> count ('package')
- telic -> atelic ('iterate')
- atelic -> telic ('telicize')
-/

-- `massify`
def massify : (count -> Prop) -> (mass -> Prop) :=
  fun (p₁ : count -> Prop) => fun(u : mass) => ∃x, (mat_cons u x) ∧ (p₁ x)

--instance : Coe (count -> Prop) (mass -> Prop) := ⟨massify⟩

-- `package`
def package : (mass -> Prop) -> (count -> Prop) :=
  fun (p₁ : mass -> Prop) => fun(x : count) => ∃u, (pack_cons x u) ∧ (p₁ u)

--instance : Coe (mass -> Prop) (count -> Prop) := ⟨package⟩

-- `iterate`
def iterate : (telic -> Prop) -> (atelic -> Prop) :=
  fun (p₁ : telic -> Prop) => fun (v : atelic) => ∃x, (iter_cons v x) ∧ (p₁ x)

--instance : Coe (telic -> Prop) (atelic -> Prop) := ⟨iterate⟩

-- `telicize`
def telicize : (atelic -> Prop) -> (telic -> Prop) :=
  fun (p₁ : atelic -> Prop) => fun (v : telic) => ∃x, (tel_cons v x) ∧ (p₁ x)

--instance : Coe (atelic -> Prop) (telic -> Prop) := ⟨telicize⟩

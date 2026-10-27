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

-- material constitution relation
axiom mat_cons : mass -> count -> Prop

namespace strategyC

inductive entity : Type where
  | mass : entity
  | count : entity

inductive event : Type where
  | telic : event
  | atelic : event

axiom mat_cons : (α : entity) -> (β : entity) -> (α = entity.mass) -> (β = entity.count) -> Prop

end strategyC

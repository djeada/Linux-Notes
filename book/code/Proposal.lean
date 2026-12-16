-- Proposal.lean: the shape of a match proposal, with its rules in the type.
-- A proposal that breaks a rule cannot be constructed, so it cannot be sent.

inductive Category where
  | volunteer
  | interest
  -- no `dating` constructor: the type itself is the opt-in list

structure Proposal where
  category  : Category
  startHour : Nat
  endHour   : Nat
  size      : Nat
  window_ok : startHour < endHour ∧ endHour ≤ 24
  small     : 3 ≤ size ∧ size ≤ 8

-- Building one supplies the proofs; `by decide` checks concrete numbers.
def saturday : Proposal :=
  { category := .volunteer, startHour := 9, endHour := 11, size := 4,
    window_ok := by decide, small := by decide }

-- This one does not compile: a pair is not a group.
-- def pair : Proposal :=
--   { category := .interest, startHour := 20, endHour := 23, size := 2,
--     window_ok := by decide, small := by decide }

theorem never_a_crowd (p : Proposal) : p.size ≤ 8 := p.small.2

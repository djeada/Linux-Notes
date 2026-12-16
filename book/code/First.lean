-- First.lean: no imports needed; everything here is in Lean's core library.

theorem two_plus_two : 2 + 2 = 4 := rfl

theorem add_zero' (n : Nat) : n + 0 = n := rfl

-- 0 + n = n is not true "by definition": addition recurses on the
-- second argument, so Lean has to do induction on n.
theorem zero_add' (n : Nat) : 0 + n = n := by
  induction n with
  | zero => rfl
  | succ k ih => rw [Nat.add_succ, ih]

-- A statement about every n that a computer can check for one n at a time
-- is not a proof; this is.
theorem succ_ne_zero' (n : Nat) : n + 1 ≠ 0 :=
  Nat.succ_ne_zero n

-- omega decides linear arithmetic over Nat and Int.
theorem small_fact (a b : Nat) (h : a ≤ b) : a + 1 ≤ b + 1 := by
  omega

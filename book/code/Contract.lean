-- Contract.lean: a contract (pre- and post-condition) as a type.

-- A contracted function returns not only the answer but a proof that the
-- answer satisfies the post-condition.  The caller cannot ignore it.

structure Clamped (lo hi : Nat) where
  value : Nat
  ge_lo : lo ≤ value
  le_hi : value ≤ hi

-- Pre-condition: lo ≤ hi.  Post-condition: the result lies in [lo, hi].
def clamp (x lo hi : Nat) (pre : lo ≤ hi) : Clamped lo hi :=
  if h1 : x < lo then
    ⟨lo, Nat.le_refl lo, pre⟩
  else if h2 : hi < x then
    ⟨hi, pre, Nat.le_refl hi⟩
  else
    ⟨x, Nat.le_of_not_lt h1, Nat.le_of_not_lt h2⟩

#eval (clamp 50 0 10 (by decide)).value   -- 10
#eval (clamp 5 0 10 (by decide)).value    -- 5

-- The Python original, for comparison:
--   def clamp(x, lo, hi):
--       assert lo <= hi
--       r = min(max(x, lo), hi)
--       assert lo <= r <= hi
--       return r
-- Python checks the asserts each time it runs.  Lean checks them once,
-- for every possible input, before the program exists.

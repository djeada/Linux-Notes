-- Division.lean: the grade-1 check `assert q * b + r == a`, as a theorem.

-- The library already proves that Nat division and remainder fit together.
-- #check shows the statement; the names are in Lean's core, not Mathlib.
#check Nat.div_add_mod   -- ∀ (m k : Nat), k * (m / k) + m % k = m
#check Nat.mod_lt        -- ∀ (x : Nat) {y : Nat}, y > 0 → x % y < y

theorem check_1234 : 7 * (1234 / 7) + 1234 % 7 = 1234 :=
  Nat.div_add_mod 1234 7

-- The same for every a and b, which no number of Python test loops can do.
theorem check_all (a b : Nat) : b * (a / b) + a % b = a :=
  Nat.div_add_mod a b

theorem remainder_small (a b : Nat) (h : b > 0) : a % b < b :=
  Nat.mod_lt a h

-- Our own repeated-subtraction division, defined the way divide.py does it,
-- with a proof that it terminates (b > 0 and a shrinks each step).
def divide (a b : Nat) (h : b > 0) : Nat × Nat :=
  if hab : a ≥ b then
    match divide (a - b) b h with
    | (q, r) => (q + 1, r)
  else
    (0, a)
termination_by a
decreasing_by omega

#eval divide 17 5 (by decide)   -- (3, 2)

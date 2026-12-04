/-!
# Soundness of the Phase 6 resolution-certificate checker

This file restates the Phase 6 certificate semantics (`python/pnp_lab/resolution.py`)
in Lean 4 core, without Mathlib, and proves the soundness theorem of
`docs/experiments/phase-6-proof-certificates-protocol.md`:

> if `check f p = true` then no assignment satisfies `f`.

Representation. A literal is a nonzero `Int` (DIMACS convention), a clause is a
`List Int`, a formula is a `List (List Int)`, and an assignment is any function
`Nat → Bool` (the value of variable `v` is `a v`). Certificate lines are zero-based,
as in the Python checker. An input step copies formula clause `i`; a resolution
step resolves two strictly earlier lines on a positive pivot variable `x`.

The checker below is also the executable checker run by `pnpcheck` (see `Main.lean`),
so the verdict of that program is the value of the function this theorem is about.
-/

namespace PnP

/-- An assignment gives every variable a truth value. -/
abbrev Assignment := Nat → Bool

/-- Truth value of a DIMACS literal. -/
def litTrue (a : Assignment) (l : Int) : Bool :=
  if 0 < l then a l.natAbs else !(a l.natAbs)

/-- A clause is true when some literal in it is true. -/
def clauseTrue (a : Assignment) : List Int → Bool
  | [] => false
  | l :: c => litTrue a l || clauseTrue a c

/-- A formula is true when every clause in it is true. -/
def cnfTrue (a : Assignment) : List (List Int) → Bool
  | [] => true
  | c :: f => clauseTrue a c && cnfTrue a f

/-- Boolean list membership. -/
def memb (x : Int) : List Int → Bool
  | [] => false
  | y :: ys => x == y || memb x ys

/-- Remove every occurrence of `x`. -/
def remove (x : Int) : List Int → List Int
  | [] => []
  | y :: ys => if y == x then remove x ys else y :: remove x ys

/-- `addAll xs acc` adds each element of `xs` not yet in `acc` (no duplicates are created). -/
def addAll : List Int → List Int → List Int
  | [], acc => acc
  | x :: xs, acc => addAll xs (if memb x acc then acc else x :: acc)

/-- The resolvent `(c \ {p}) ∪ (d \ {q})`, duplicate-free. Duplicates must not be kept:
in DAG-shaped certificates a reused line would otherwise duplicate literals along every
reuse chain (audit finding A-16). -/
def resolvent (p q : Int) (c d : List Int) : List Int :=
  addAll (remove q d) (addAll (remove p c) [])

/-- Resolvent on pivot variable `x`, in whichever orientation applies (left first,
as in `_resolve` in the Python checker); `none` if neither applies. -/
def resolve (c d : List Int) (x : Int) : Option (List Int) :=
  if memb x c && memb (-x) d then some (resolvent x (-x) c d)
  else if memb (-x) c && memb x d then some (resolvent (-x) x c d)
  else none

/-- Zero-based list lookup. -/
def nth {α : Type} : List α → Nat → Option α
  | [], _ => none
  | a :: _, 0 => some a
  | _ :: as, n + 1 => nth as n

/-- A certificate line. -/
inductive Step where
  | input (i : Nat)
  | resolve (l r : Nat) (x : Int)
  deriving Repr

/-- The clause a step derives, given the lines `acc` derived so far. -/
def stepClause (f acc : List (List Int)) : Step → Option (List Int)
  | .input i => nth f i
  | .resolve l r x =>
    if 0 < x then
      (nth acc l).bind fun c => (nth acc r).bind fun d => resolve c d x
    else none

/-- Derive all lines in order; `none` on the first invalid step. -/
def run (f : List (List Int)) : List Step → List (List Int) → Option (List (List Int))
  | [], acc => some acc
  | s :: ss, acc =>
    match stepClause f acc s with
    | some c => run f ss (acc ++ [c])
    | none => none

/-- Last element. -/
def last? {α : Type} : List α → Option α
  | [] => none
  | [a] => some a
  | _ :: b :: as => last? (b :: as)

/-- The checker: every step is valid and the final line is the empty clause. -/
def check (f : List (List Int)) (p : List Step) : Bool :=
  match run f p [] with
  | none => false
  | some acc =>
    match last? acc with
    | some [] => true
    | _ => false

/-! ## Lemmas -/

theorem litTrue_neg (a : Assignment) {x : Int} (hx : 0 < x) :
    litTrue a (-x) = !litTrue a x := by
  have h1 : ¬ (0 < -x) := by omega
  unfold litTrue
  rw [if_neg h1, if_pos hx, Int.natAbs_neg]

theorem exists_of_clauseTrue {a : Assignment} :
    ∀ {c : List Int}, clauseTrue a c = true → ∃ l, l ∈ c ∧ litTrue a l = true
  | [], h => by simp [clauseTrue] at h
  | l :: c, h => by
    simp only [clauseTrue, Bool.or_eq_true] at h
    cases h with
    | inl h => exact ⟨l, List.Mem.head _, h⟩
    | inr h =>
      have ⟨l', hm, hl⟩ := exists_of_clauseTrue h
      exact ⟨l', List.Mem.tail _ hm, hl⟩

theorem clauseTrue_of_mem {a : Assignment} {l : Int} :
    ∀ {c : List Int}, l ∈ c → litTrue a l = true → clauseTrue a c = true
  | [], hm, _ => by cases hm
  | _ :: _, hm, hl => by
    simp only [clauseTrue, Bool.or_eq_true]
    cases hm with
    | head => exact Or.inl hl
    | tail _ hm' => exact Or.inr (clauseTrue_of_mem hm' hl)

theorem clauseTrue_of_cnfTrue {a : Assignment} {c : List Int} :
    ∀ {f : List (List Int)}, c ∈ f → cnfTrue a f = true → clauseTrue a c = true
  | [], hm, _ => by cases hm
  | _ :: _, hm, h => by
    simp only [cnfTrue, Bool.and_eq_true] at h
    cases hm with
    | head => exact h.1
    | tail _ hm' => exact clauseTrue_of_cnfTrue hm' h.2

theorem mem_remove_of {x y : Int} :
    ∀ {c : List Int}, y ∈ c → y ≠ x → y ∈ remove x c
  | [], hm, _ => by cases hm
  | _ :: _, hm, hne => by
    simp only [remove]
    split
    next hz =>
      cases hm with
      | head => exact absurd (beq_iff_eq.mp hz) hne
      | tail _ hm' => exact mem_remove_of hm' hne
    next =>
      cases hm with
      | head => exact List.Mem.head _
      | tail _ hm' => exact List.Mem.tail _ (mem_remove_of hm' hne)

theorem nth_mem {α : Type} : ∀ {l : List α} {n : Nat} {a : α}, nth l n = some a → a ∈ l
  | [], _, _, h => by simp [nth] at h
  | _ :: _, 0, _, h => by
    simp only [nth, Option.some.injEq] at h
    subst h
    exact List.Mem.head _
  | _ :: _, _ + 1, _, h => by
    simp only [nth] at h
    exact List.Mem.tail _ (nth_mem h)

theorem last_mem {α : Type} : ∀ {l : List α} {a : α}, last? l = some a → a ∈ l
  | [], _, h => by simp [last?] at h
  | [_], _, h => by
    simp only [last?, Option.some.injEq] at h
    subst h
    exact List.Mem.head _
  | _ :: _ :: _, _, h => by
    simp only [last?] at h
    exact List.Mem.tail _ (last_mem h)

theorem mem_of_memb : ∀ {x : Int} {l : List Int}, memb x l = true → x ∈ l
  | _, [], h => by simp [memb] at h
  | _, _ :: _, h => by
    simp only [memb, Bool.or_eq_true, beq_iff_eq] at h
    cases h with
    | inl h => subst h; exact List.Mem.head _
    | inr h => exact List.Mem.tail _ (mem_of_memb h)

theorem mem_addAll_acc : ∀ {y : Int} {xs acc : List Int}, y ∈ acc → y ∈ addAll xs acc
  | _, [], _, h => by simp only [addAll]; exact h
  | _, _ :: _, _, h => by
    simp only [addAll]
    apply mem_addAll_acc
    split
    next => exact h
    next => exact List.Mem.tail _ h

theorem mem_addAll : ∀ {y : Int} {xs acc : List Int}, y ∈ xs → y ∈ addAll xs acc
  | _, [], _, h => by cases h
  | _, _ :: _, _, h => by
    simp only [addAll]
    cases h with
    | head =>
      apply mem_addAll_acc
      split
      next hm => exact mem_of_memb hm
      next => exact List.Mem.head _
    | tail _ h => exact mem_addAll h

/-- Core of soundness: removing complementary literals `p`, `q` from two true
clauses leaves a true clause. Pivot membership is not needed for soundness. -/
theorem resolvent_sound {a : Assignment} {p q : Int}
    (hpq : litTrue a q = !litTrue a p) {c d : List Int}
    (hc : clauseTrue a c = true) (hd : clauseTrue a d = true) :
    clauseTrue a (resolvent p q c d) = true := by
  have ⟨l, hl, hlt⟩ := exists_of_clauseTrue hc
  have ⟨m, hm, hmt⟩ := exists_of_clauseTrue hd
  by_cases h1 : l = p
  · have hmq : m ≠ q := by
      intro e
      rw [e, hpq, ← h1, hlt] at hmt
      simp at hmt
    exact clauseTrue_of_mem (mem_addAll (mem_remove_of hm hmq)) hmt
  · exact clauseTrue_of_mem (mem_addAll_acc (mem_addAll (mem_remove_of hl h1))) hlt

theorem resolve_sound {a : Assignment} {c d r : List Int} {x : Int} (hx : 0 < x)
    (h : resolve c d x = some r) (hc : clauseTrue a c = true) (hd : clauseTrue a d = true) :
    clauseTrue a r = true := by
  unfold resolve at h
  split at h
  next =>
    simp only [Option.some.injEq] at h
    subst h
    exact resolvent_sound (litTrue_neg a hx) hc hd
  next =>
    split at h
    next =>
      simp only [Option.some.injEq] at h
      subst h
      have hpq : litTrue a x = !litTrue a (-x) := by
        rw [litTrue_neg a hx]
        simp
      exact resolvent_sound hpq hc hd
    next => cases h

theorem stepClause_sound {a : Assignment} {f acc : List (List Int)} {c : List Int}
    (hf : cnfTrue a f = true) (hacc : ∀ d, d ∈ acc → clauseTrue a d = true) :
    ∀ {s : Step}, stepClause f acc s = some c → clauseTrue a c = true
  | .input _, h => by
    simp only [stepClause] at h
    exact clauseTrue_of_cnfTrue (nth_mem h) hf
  | .resolve l r x, h => by
    simp only [stepClause] at h
    split at h
    next hx =>
      cases hl : nth acc l with
      | none => simp [hl, Option.bind] at h
      | some cl =>
        cases hr : nth acc r with
        | none => simp [hl, hr, Option.bind] at h
        | some cr =>
          simp only [hl, hr, Option.bind] at h
          exact resolve_sound hx h (hacc _ (nth_mem hl)) (hacc _ (nth_mem hr))
    next => cases h

/-- Every line derived by `run` is true under any assignment that satisfies `f`. -/
theorem run_sound {a : Assignment} {f : List (List Int)} (hf : cnfTrue a f = true) :
    ∀ (ss : List Step) (acc out : List (List Int)),
      (∀ d, d ∈ acc → clauseTrue a d = true) →
      run f ss acc = some out → ∀ d, d ∈ out → clauseTrue a d = true
  | [], acc, out, hacc, h => by
    simp only [run, Option.some.injEq] at h
    subst h
    exact hacc
  | s :: ss, acc, out, hacc, h => by
    simp only [run] at h
    split at h
    next c hc =>
      refine run_sound hf ss (acc ++ [c]) out ?_ h
      intro d hd
      cases List.mem_append.mp hd with
      | inl hd => exact hacc d hd
      | inr hd =>
        cases hd with
        | head => exact stepClause_sound hf hacc hc
        | tail _ hd => cases hd
    next => cases h

/-! ## Main theorem -/

/-- **Soundness.** If the checker accepts certificate `p` for formula `f`, then no
assignment satisfies `f`. -/
theorem check_sound {f : List (List Int)} {p : List Step} (h : check f p = true)
    (a : Assignment) : cnfTrue a f = false := by
  cases hf : cnfTrue a f with
  | false => rfl
  | true =>
    exfalso
    unfold check at h
    split at h
    next => cases h
    next acc hrun =>
      split at h
      next hlast =>
        have hall := run_sound hf p [] acc (fun d hd => by cases hd) hrun
        have hempty := hall [] (last_mem hlast)
        simp [clauseTrue] at hempty
      next => cases h

/-! ## Executable sanity checks (evaluated by the kernel) -/

-- x1 and ¬x1: input, input, resolve on 1.
example : check [[1], [-1]] [.input 0, .input 1, .resolve 0 1 1] = true := by decide
-- Same, with the parents in the other orientation.
example : check [[1], [-1]] [.input 1, .input 0, .resolve 0 1 1] = true := by decide
-- Wrong pivot.
example : check [[1], [-1]] [.input 0, .input 1, .resolve 0 1 2] = false := by decide
-- Negative pivots are rejected.
example : check [[1], [-1]] [.input 0, .input 1, .resolve 0 1 (-1)] = false := by decide
-- Forward references are rejected.
example : check [[1], [-1]] [.input 0, .resolve 0 1 1, .input 1] = false := by decide
-- Final line must be empty.
example : check [[1, 2], [-1]] [.input 0, .input 1, .resolve 0 1 1] = false := by decide
-- A reused line (DAG shape): the duplicate-free resolvent keeps clauses small.
example : check [[1, 2], [-1, 2], [-2, 3], [-2, -3]]
    [.input 0, .input 1, .resolve 0 1 1, .input 2, .resolve 2 3 2, .input 3, .resolve 2 5 2,
     .resolve 4 6 3] = true := by decide
example : resolvent 1 (-1) [1, 2, 3] [-1, 2, 3] = [3, 2] := by decide
-- The empty certificate is rejected.
example : check [[]] [] = false := by decide

end PnP

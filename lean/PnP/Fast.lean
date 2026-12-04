import PnP.Resolution

/-!
# An array-based checker with its own soundness proof (Phase 9)

`check` in `PnP.Resolution` appends to a list and looks lines up by walking it, so it is
quadratic in certificate length. `checkFast` stores the formula and the derived lines in
arrays (amortised O(1) push and lookup). Its soundness is proved directly below, with the
same per-line invariant as `run_sound`: every stored line is true under every model of `f`.
-/

namespace PnP

def stepClauseA (fa acc : Array (List Int)) : Step → Option (List Int)
  | .input i => fa[i]?
  | .resolve l r x =>
    if 0 < x then
      match acc[l]?, acc[r]? with
      | some c, some d => resolve c d x
      | _, _ => none
    else none

def runA (fa : Array (List Int)) : List Step → Array (List Int) → Option (Array (List Int))
  | [], acc => some acc
  | s :: ss, acc =>
    match stepClauseA fa acc s with
    | some c => runA fa ss (acc.push c)
    | none => none

def checkFast (f : List (List Int)) (p : List Step) : Bool :=
  match runA f.toArray p #[] with
  | none => false
  | some acc =>
    match acc[acc.size - 1]? with
    | some [] => true
    | _ => false

theorem mem_of_getElem? {α : Type} : ∀ {l : List α} {i : Nat} {c : α}, l[i]? = some c → c ∈ l
  | [], _, _, h => by simp at h
  | _ :: _, 0, _, h => by
    simp at h
    subst h
    exact List.Mem.head _
  | _ :: _, _ + 1, _, h => by
    simp at h
    exact List.Mem.tail _ (mem_of_getElem? h)

theorem mem_of_toArray_getElem? {α : Type} {l : List α} {i : Nat} {c : α}
    (h : l.toArray[i]? = some c) : c ∈ l := by
  simp only [List.getElem?_toArray] at h
  exact mem_of_getElem? h

/-- Lines of an array: membership through any successful lookup. -/
def AllTrue (a : Assignment) (acc : Array (List Int)) : Prop :=
  ∀ (i : Nat) (c : List Int), acc[i]? = some c → clauseTrue a c = true

theorem allTrue_empty (a : Assignment) : AllTrue a #[] := by
  intro i c h
  simp at h

theorem allTrue_push {a : Assignment} {acc : Array (List Int)} {c : List Int}
    (hacc : AllTrue a acc) (hc : clauseTrue a c = true) : AllTrue a (acc.push c) := by
  intro i d h
  rw [Array.getElem?_push] at h
  split at h
  next => simp only [Option.some.injEq] at h; subst h; exact hc
  next => exact hacc i d h

theorem stepClauseA_sound {a : Assignment} {f : List (List Int)} {acc : Array (List Int)}
    {c : List Int} (hf : cnfTrue a f = true) (hacc : AllTrue a acc) :
    ∀ {s : Step}, stepClauseA f.toArray acc s = some c → clauseTrue a c = true
  | .input _, h => by
    simp only [stepClauseA] at h
    exact clauseTrue_of_cnfTrue (mem_of_toArray_getElem? h) hf
  | .resolve l r x, h => by
    simp only [stepClauseA] at h
    split at h
    next hx =>
      split at h
      next cl cr hl hr => exact resolve_sound hx h (hacc l cl hl) (hacc r cr hr)
      next => cases h
    next => cases h

theorem runA_sound {a : Assignment} {f : List (List Int)} (hf : cnfTrue a f = true) :
    ∀ (ss : List Step) (acc out : Array (List Int)),
      AllTrue a acc → runA f.toArray ss acc = some out → AllTrue a out
  | [], acc, out, hacc, h => by
    simp only [runA, Option.some.injEq] at h
    subst h
    exact hacc
  | s :: ss, acc, out, hacc, h => by
    simp only [runA] at h
    split at h
    next c hc => exact runA_sound hf ss (acc.push c) out (allTrue_push hacc (stepClauseA_sound hf hacc hc)) h
    next => cases h

/-- **Soundness of the fast checker.** -/
theorem checkFast_sound {f : List (List Int)} {p : List Step} (h : checkFast f p = true)
    (a : Assignment) : cnfTrue a f = false := by
  cases hf : cnfTrue a f with
  | false => rfl
  | true =>
    exfalso
    unfold checkFast at h
    split at h
    next => cases h
    next acc hrun =>
      split at h
      next hlast =>
        have hall := runA_sound hf p #[] acc (allTrue_empty a) hrun
        have hempty := hall _ [] hlast
        simp [clauseTrue] at hempty
      next => cases h

example : checkFast [[1], [-1]] [.input 0, .input 1, .resolve 0 1 1] = true := by decide
example : checkFast [[1], [-1]] [.input 0, .input 1, .resolve 0 1 2] = false := by decide
example : checkFast [[1], [-1]] [.input 0, .resolve 0 1 1, .input 1] = false := by decide
example : checkFast [[]] [] = false := by decide

end PnP

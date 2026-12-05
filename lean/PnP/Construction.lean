import PnP.Fast

/-!
# The Phase 7 construction, machine-checked (Phase 11)

`docs/experiments/phase-7-construction-proof.md` proves on paper that a DPLL search with
unit propagation, pure-literal elimination and branching yields a tree-like resolution
refutation on every UNSAT run: Lemma U (unit unwinding), Lemma P (pure literals need no
step), and the decision combination. This file implements that construction in Lean as
`search` and proves it:

* `search_closed`: every closed result carries a proof tree whose clause is falsified by
  the incoming assignment and built only from input clauses that assignment does not
  satisfy (the invariant that makes Lemma P work);
* `steps_checkFast`: the flattened tree is accepted by `checkFast`;
* `solve_unsat_sound` / `solve_sat_sound`: UNSAT answers come with an accepted
  certificate (hence, by `checkFast_sound`, the formula has no model), and SAT answers
  are models.

Partial assignments are lists of true literals. The search is bounded by a fuel argument
that limits its depth; when it runs out, the result is `unknown`. Nothing is claimed for
that case.
-/

namespace PnP

/-! ## Partial assignments and clause status -/

abbrev PA := List Int

def isTrue (σ : PA) (l : Int) : Bool := memb l σ
def isFalse (σ : PA) (l : Int) : Bool := memb (-l) σ

def anyB (p : Int → Bool) : List Int → Bool
  | [] => false
  | l :: c => p l || anyB p c

def allB (p : Int → Bool) : List Int → Bool
  | [] => true
  | l :: c => p l && allB p c

def allC (p : List Int → Bool) : List (List Int) → Bool
  | [] => true
  | c :: f => p c && allC p f

def satB (σ : PA) (c : List Int) : Bool := anyB (isTrue σ) c
def falsB (σ : PA) (c : List Int) : Bool := allB (isFalse σ) c

/-- Nonzero literals of `c` that are neither true nor false under `σ`. -/
def unassigned (σ : PA) : List Int → List Int
  | [] => []
  | l :: c =>
    if l != 0 && !isTrue σ l && !isFalse σ l then l :: unassigned σ c else unassigned σ c

/-- `some l` if `l` is the only unassigned literal of `c` and every other literal is false. -/
def unitLit (σ : PA) (c : List Int) : Option Int :=
  match unassigned σ c with
  | [l] => if allB (fun m => m == l || isFalse σ m) c then some l else none
  | _ => none

/-- First clause satisfying `p`, with its zero-based index (offset `i`). -/
def findClause (p : List Int → Bool) : List (List Int) → Nat → Option (Nat × List Int)
  | [], _ => none
  | c :: cs, i => if p c then some (i, c) else findClause p cs (i + 1)

/-- `p` is pure: no clause not satisfied by `σ` contains `¬p`. -/
def pureB (f : List (List Int)) (σ : PA) (p : Int) : Bool :=
  allC (fun c => satB σ c || !memb (-p) c) f

def firstWith (p : Int → Bool) : List Int → Option Int
  | [] => none
  | l :: ls => if p l then some l else firstWith p ls

def allUnassigned (σ : PA) : List (List Int) → List Int
  | [] => []
  | c :: f => unassigned σ c ++ allUnassigned σ f

def absI (l : Int) : Int := if 0 < l then l else -l

/-! ## Proof trees and the search -/

inductive PTree where
  | leaf (i : Nat)
  | res (a b : PTree) (x : Int)
  deriving Repr

/-- The clause a tree derives, with the semantics of `stepClause`. -/
def PTree.clause (f : List (List Int)) : PTree → Option (List Int)
  | .leaf i => nth f i
  | .res a b x =>
    if 0 < x then
      match a.clause f, b.clause f with
      | some c, some d => resolve c d x
      | _, _ => none
    else none

inductive Outcome where
  | sat (σ : PA)
  | closed (t : PTree) (d : List Int)
  | unknown
  deriving Repr

/-- DPLL with the Phase 7 certificate construction. Order of rules: conflict, all
clauses satisfied, unit propagation, pure literal, decision on the first unassigned
literal (positive branch first). A closed child whose clause does not mention the
decision variable closes the node by itself, without exploring the other branch. -/
def search (f : List (List Int)) : Nat → PA → Outcome
  | 0, _ => .unknown
  | k + 1, σ =>
    match findClause (falsB σ) f 0 with
    | some (i, c) => .closed (.leaf i) c
    | none =>
      if allC (satB σ) f then .sat σ else
      match findClause (fun c => (unitLit σ c).isSome) f 0 with
      | some (i, c) =>
        match unitLit σ c with
        | some l =>
          match search f k (l :: σ) with
          | .closed t d =>
            if memb (-l) d then
              match resolve d c (absI l) with
              | some d' => .closed (.res t (.leaf i) (absI l)) d'
              | none => .unknown
            else .closed t d
          | o => o
        | none => .unknown
      | none =>
        match firstWith (pureB f σ) (allUnassigned σ f) with
        | some p => search f k (p :: σ)
        | none =>
          match allUnassigned σ f with
          | [] => .unknown
          | l :: _ =>
            match search f k (absI l :: σ) with
            | .closed t1 d1 =>
              if memb (-(absI l)) d1 then
                match search f k (-(absI l) :: σ) with
                | .closed t0 d0 =>
                  if memb (absI l) d0 then
                    match resolve d1 d0 (absI l) with
                    | some d => .closed (.res t1 t0 (absI l)) d
                    | none => .unknown
                  else .closed t0 d0
                | o => o
              else .closed t1 d1
            | o => o

/-! ## Basic lemmas -/

theorem memb_of_mem : ∀ {x : Int} {l : List Int}, x ∈ l → memb x l = true
  | _, [], h => by cases h
  | _, _ :: _, h => by
    simp only [memb, Bool.or_eq_true, beq_iff_eq]
    cases h with
    | head => exact Or.inl rfl
    | tail _ h => exact Or.inr (memb_of_mem h)

theorem memb_iff {x : Int} {l : List Int} : memb x l = true ↔ x ∈ l :=
  ⟨mem_of_memb, memb_of_mem⟩

theorem memb_false_iff {x : Int} {l : List Int} : memb x l = false ↔ x ∉ l := by
  rw [← memb_iff]; cases memb x l <;> simp

theorem allB_iff {p : Int → Bool} : ∀ {c : List Int}, allB p c = true ↔ ∀ x, x ∈ c → p x = true
  | [] => by simp [allB]
  | l :: c => by
    simp only [allB, Bool.and_eq_true, allB_iff, List.mem_cons]
    constructor
    · intro ⟨h1, h2⟩ x hx
      cases hx with
      | inl e => subst e; exact h1
      | inr hx => exact h2 x hx
    · intro h
      exact ⟨h l (Or.inl rfl), fun x hx => h x (Or.inr hx)⟩

theorem anyB_iff {p : Int → Bool} : ∀ {c : List Int}, anyB p c = true ↔ ∃ x, x ∈ c ∧ p x = true
  | [] => by simp [anyB]
  | l :: c => by
    simp only [anyB, Bool.or_eq_true, anyB_iff, List.mem_cons]
    constructor
    · intro h
      cases h with
      | inl h => exact ⟨l, Or.inl rfl, h⟩
      | inr h => have ⟨x, hx, hp⟩ := h; exact ⟨x, Or.inr hx, hp⟩
    · intro ⟨x, hx, hp⟩
      cases hx with
      | inl e => subst e; exact Or.inl hp
      | inr hx => exact Or.inr ⟨x, hx, hp⟩

theorem allC_iff {p : List Int → Bool} :
    ∀ {f : List (List Int)}, allC p f = true ↔ ∀ c, c ∈ f → p c = true
  | [] => by simp [allC]
  | c :: f => by
    simp only [allC, Bool.and_eq_true, allC_iff, List.mem_cons]
    constructor
    · intro ⟨h1, h2⟩ d hd
      cases hd with
      | inl e => subst e; exact h1
      | inr hd => exact h2 d hd
    · intro h
      exact ⟨h c (Or.inl rfl), fun d hd => h d (Or.inr hd)⟩

theorem mem_unassigned {σ : PA} {l : Int} :
    ∀ {c : List Int}, l ∈ unassigned σ c → l ∈ c ∧ l ≠ 0 ∧ l ∉ σ ∧ -l ∉ σ
  | [], h => by simp [unassigned] at h
  | m :: c, h => by
    simp only [unassigned] at h
    split at h
    next hm =>
      simp only [Bool.and_eq_true, Bool.not_eq_true', bne_iff_ne, ne_eq] at hm
      cases h with
      | head =>
        refine ⟨List.Mem.head _, hm.1.1, ?_, ?_⟩
        · exact memb_false_iff.mp hm.1.2
        · exact memb_false_iff.mp hm.2
      | tail _ h =>
        have ⟨h1, h2, h3, h4⟩ := mem_unassigned h
        exact ⟨List.Mem.tail _ h1, h2, h3, h4⟩
    next =>
      have ⟨h1, h2, h3, h4⟩ := mem_unassigned h
      exact ⟨List.Mem.tail _ h1, h2, h3, h4⟩

theorem unitLit_spec {σ : PA} {c : List Int} {l : Int} (h : unitLit σ c = some l) :
    l ∈ c ∧ l ≠ 0 ∧ l ∉ σ ∧ -l ∉ σ ∧ ∀ m, m ∈ c → m = l ∨ -m ∈ σ := by
  unfold unitLit at h
  split at h
  next l' hu =>
    split at h
    next hall =>
      simp only [Option.some.injEq] at h
      subst h
      have hmem : l' ∈ unassigned σ c := by rw [hu]; exact List.Mem.head _
      have ⟨h1, h2, h3, h4⟩ := mem_unassigned hmem
      refine ⟨h1, h2, h3, h4, fun m hm => ?_⟩
      have := allB_iff.mp hall m hm
      simp only [Bool.or_eq_true, beq_iff_eq, isFalse] at this
      cases this with
      | inl e => exact Or.inl e
      | inr e => exact Or.inr (mem_of_memb e)
    next => cases h
  next => cases h

theorem findClause_spec {p : List Int → Bool} :
    ∀ {cs : List (List Int)} {i j : Nat} {c : List Int},
      findClause p cs i = some (j, c) → p c = true ∧ i ≤ j ∧ nth cs (j - i) = some c
  | [], _, _, _, h => by simp [findClause] at h
  | d :: cs, i, j, c, h => by
    simp only [findClause] at h
    split at h
    next hp =>
      simp only [Option.some.injEq, Prod.mk.injEq] at h
      obtain ⟨rfl, rfl⟩ := h
      exact ⟨hp, Nat.le_refl _, by simp [nth]⟩
    next =>
      have ⟨h1, h2, h3⟩ := findClause_spec h
      refine ⟨h1, by omega, ?_⟩
      have e : j - i = (j - (i + 1)) + 1 := by omega
      rw [e]
      simpa [nth] using h3

theorem findClause_spec0 {p : List Int → Bool} {f : List (List Int)} {j : Nat} {c : List Int}
    (h : findClause p f 0 = some (j, c)) : p c = true ∧ nth f j = some c := by
  have ⟨h1, _, h3⟩ := findClause_spec h
  simpa using And.intro h1 h3

theorem firstWith_spec {p : Int → Bool} :
    ∀ {ls : List Int} {l : Int}, firstWith p ls = some l → p l = true ∧ l ∈ ls
  | [], _, h => by simp [firstWith] at h
  | m :: ls, l, h => by
    simp only [firstWith] at h
    split at h
    next hp =>
      simp only [Option.some.injEq] at h
      subst h
      exact ⟨hp, List.Mem.head _⟩
    next =>
      have ⟨h1, h2⟩ := firstWith_spec h
      exact ⟨h1, List.Mem.tail _ h2⟩

theorem mem_allUnassigned {σ : PA} {l : Int} :
    ∀ {f : List (List Int)}, l ∈ allUnassigned σ f → l ≠ 0 ∧ l ∉ σ ∧ -l ∉ σ
  | [], h => by simp [allUnassigned] at h
  | c :: f, h => by
    simp only [allUnassigned, List.mem_append] at h
    cases h with
    | inl h => have ⟨_, h2, h3, h4⟩ := mem_unassigned h; exact ⟨h2, h3, h4⟩
    | inr h => exact mem_allUnassigned h

theorem absI_pos {l : Int} (h : l ≠ 0) : 0 < absI l := by
  unfold absI; split <;> omega

theorem absI_cases (l : Int) : absI l = l ∨ absI l = -l := by
  unfold absI; split
  · exact Or.inl rfl
  · exact Or.inr rfl

theorem absI_unassigned {σ : PA} {l : Int} (h1 : l ∉ σ) (h2 : -l ∉ σ) :
    absI l ∉ σ ∧ -(absI l) ∉ σ := by
  cases absI_cases l with
  | inl e => rw [e]; exact ⟨h1, h2⟩
  | inr e => rw [e, Int.neg_neg]; exact ⟨h2, h1⟩

/-! ## Membership in a resolvent -/

theorem mem_of_mem_remove {x y : Int} : ∀ {c : List Int}, y ∈ remove x c → y ∈ c ∧ y ≠ x
  | [], h => by simp [remove] at h
  | z :: c, h => by
    simp only [remove] at h
    split at h
    next => have ⟨h1, h2⟩ := mem_of_mem_remove h; exact ⟨List.Mem.tail _ h1, h2⟩
    next hz =>
      cases h with
      | head =>
        refine ⟨List.Mem.head _, fun e => hz ?_⟩
        rw [e]; exact beq_self_eq_true x
      | tail _ h => have ⟨h1, h2⟩ := mem_of_mem_remove h; exact ⟨List.Mem.tail _ h1, h2⟩

theorem mem_of_mem_addAll {y : Int} : ∀ {xs acc : List Int}, y ∈ addAll xs acc → y ∈ xs ∨ y ∈ acc
  | [], _, h => Or.inr h
  | x :: xs, acc, h => by
    simp only [addAll] at h
    cases mem_of_mem_addAll h with
    | inl h => exact Or.inl (List.Mem.tail _ h)
    | inr h =>
      split at h
      next => exact Or.inr h
      next =>
        cases h with
        | head => exact Or.inl (List.Mem.head _)
        | tail _ h => exact Or.inr h

theorem mem_resolvent {p q y : Int} {c d : List Int} (h : y ∈ resolvent p q c d) :
    (y ∈ c ∧ y ≠ p) ∨ (y ∈ d ∧ y ≠ q) := by
  unfold resolvent at h
  cases mem_of_mem_addAll h with
  | inl h => exact Or.inr (mem_of_mem_remove h)
  | inr h =>
    cases mem_of_mem_addAll h with
    | inl h => exact Or.inl (mem_of_mem_remove h)
    | inr h => cases h

/-- Either orientation of `resolve`, with where each literal of the result comes from. -/
theorem mem_resolve {c d r : List Int} {x : Int} (h : resolve c d x = some r) :
    (x ∈ c ∧ -x ∈ d ∧ ∀ y, y ∈ r → (y ∈ c ∧ y ≠ x) ∨ (y ∈ d ∧ y ≠ -x)) ∨
    (-x ∈ c ∧ x ∈ d ∧ ∀ y, y ∈ r → (y ∈ c ∧ y ≠ -x) ∨ (y ∈ d ∧ y ≠ x)) := by
  unfold resolve at h
  split at h
  next hc =>
    simp only [Bool.and_eq_true] at hc
    simp only [Option.some.injEq] at h
    subst h
    exact Or.inl ⟨mem_of_memb hc.1, mem_of_memb hc.2, fun y hy => mem_resolvent hy⟩
  next =>
    split at h
    next hc =>
      simp only [Bool.and_eq_true] at hc
      simp only [Option.some.injEq] at h
      subst h
      exact Or.inr ⟨mem_of_memb hc.1, mem_of_memb hc.2, fun y hy => mem_resolvent hy⟩
    next => cases h

/-- The pivot conditions the construction establishes make `resolve` succeed, so the
`none => .unknown` branches of `search` after a resolution are unreachable. -/
theorem resolve_isSome {c d : List Int} {x : Int} (hc : -x ∈ c) (hd : x ∈ d) :
    (resolve c d x).isSome = true := by
  unfold resolve
  split
  · rfl
  · rw [if_pos (by simp [memb_of_mem hc, memb_of_mem hd])]; rfl

/-! ## The invariant -/

/-- Every literal of `d` is false under `σ`. -/
def Falsified (σ : PA) (d : List Int) : Prop := ∀ l, l ∈ d → -l ∈ σ

/-- No literal is assigned both ways (this also excludes `0`, since `-0 = 0`). -/
def Consistent (σ : PA) : Prop := ∀ l, l ∈ σ → -l ∉ σ

/-- Every literal of `d` occurs in an input clause with no true literal under `σ`. -/
def Origin (f : List (List Int)) (σ : PA) (d : List Int) : Prop :=
  ∀ l, l ∈ d → ∃ c, c ∈ f ∧ l ∈ c ∧ ∀ m, m ∈ c → m ∉ σ

theorem consistent_cons {σ : PA} {l : Int} (hσ : Consistent σ) (h0 : l ≠ 0) (h1 : l ∉ σ)
    (h2 : -l ∉ σ) : Consistent (l :: σ) := by
  intro m hm hneg
  rcases List.mem_cons.mp hm with e | hm
  · subst e
    rcases List.mem_cons.mp hneg with e | h
    · omega
    · exact h2 h
  · rcases List.mem_cons.mp hneg with e | h
    · have : m = -l := by omega
      subst this; exact h2 hm
    · exact hσ m hm h

theorem falsified_drop {σ : PA} {l : Int} {d : List Int} (h : Falsified (l :: σ) d)
    (hl : -l ∉ d) : Falsified σ d := by
  intro m hm
  rcases List.mem_cons.mp (h m hm) with e | h
  · have : m = -l := by omega
    subst this; exact absurd hm hl
  · exact h

theorem origin_mono {f : List (List Int)} {σ : PA} {l : Int} {d : List Int}
    (h : Origin f (l :: σ) d) : Origin f σ d := by
  intro m hm
  have ⟨c, hc, hmc, hall⟩ := h m hm
  exact ⟨c, hc, hmc, fun x hx hxσ => hall x hx (List.Mem.tail _ hxσ)⟩

theorem not_mem_of_neg_mem {σ : PA} (hσ : Consistent σ) {m : Int} (h : -m ∈ σ) : m ∉ σ := by
  intro hm
  exact hσ m hm h

/-- A clause with an unassigned literal `l` and every other literal false has no true
literal (a unit reason is not satisfied). -/
theorem reason_unsat {σ : PA} (hσ : Consistent σ) {c : List Int} {l : Int} (hl : l ∉ σ)
    (hc : ∀ m, m ∈ c → m = l ∨ -m ∈ σ) : ∀ m, m ∈ c → m ∉ σ := by
  intro m hm
  cases hc m hm with
  | inl e => rw [e]; exact hl
  | inr h => exact not_mem_of_neg_mem hσ h

/-! ## Lemma U, Lemma P and the decision step -/

/-- **Lemma U** (unit unwinding), in the form used by `search`. -/
theorem lemmaU {f : List (List Int)} {σ : PA} (hσ : Consistent σ) {l : Int} {c d d' : List Int}
    (hcf : c ∈ f) (hl0 : l ≠ 0) (hl1 : l ∉ σ) (hl2 : -l ∉ σ)
    (hc : ∀ m, m ∈ c → m = l ∨ -m ∈ σ)
    (hd : Falsified (l :: σ) d) (ho : Origin f (l :: σ) d)
    (hr : resolve d c (absI l) = some d') :
    Falsified σ d' ∧ Origin f σ d' := by
  -- literals of `d` other than `-l` are false under `σ`
  have hD : ∀ y, y ∈ d → y ≠ -l → -y ∈ σ := by
    intro y hy hne
    rcases List.mem_cons.mp (hd y hy) with e | h
    · exact absurd (by omega) hne
    · exact h
  -- `l ∉ d`: it would be false under `l :: σ`, i.e. `-l = l` or `-l ∈ σ`
  have hld : l ∉ d := by
    intro h
    rcases List.mem_cons.mp (hd l h) with e | h
    · omega
    · exact hl2 h
  have hnlc : -l ∉ c := by
    intro h
    cases hc (-l) h with
    | inl e => omega
    | inr e => exact hl1 (by rw [Int.neg_neg] at e; exact e)
  have hcu := reason_unsat hσ hl1 hc
  constructor
  · intro y hy
    cases mem_resolve hr with
    | inl h =>
      have ⟨hxd, _, hall⟩ := h
      cases absI_cases l with
      | inl e => rw [e] at hxd; exact absurd hxd hld
      | inr e =>
        rw [e] at hall
        cases hall y hy with
        | inl h => exact hD y h.1 h.2
        | inr h =>
          cases hc y h.1 with
          | inl e' => exact absurd (by rw [e']; exact Int.neg_neg l |>.symm) h.2
          | inr h' => exact h'
    | inr h =>
      have ⟨hxd, _, hall⟩ := h
      cases absI_cases l with
      | inl e =>
        rw [e] at hall
        cases hall y hy with
        | inl h => exact hD y h.1 h.2
        | inr h =>
          cases hc y h.1 with
          | inl e' => exact absurd e' h.2
          | inr h' => exact h'
      | inr e => rw [e, Int.neg_neg] at hxd; exact absurd hxd hld
  · intro y hy
    cases mem_resolve hr with
    | inl h =>
      have ⟨_, _, hall⟩ := h
      cases hall y hy with
      | inl h => exact origin_mono ho y h.1
      | inr h => exact ⟨c, hcf, h.1, hcu⟩
    | inr h =>
      have ⟨_, _, hall⟩ := h
      cases hall y hy with
      | inl h => exact origin_mono ho y h.1
      | inr h => exact ⟨c, hcf, h.1, hcu⟩

/-- **Lemma P** (pure literals need no step). -/
theorem lemmaP {f : List (List Int)} {σ : PA} {p : Int} {d : List Int}
    (hpure : pureB f σ p = true) (hd : Falsified (p :: σ) d) (ho : Origin f (p :: σ) d) :
    Falsified σ d ∧ Origin f σ d := by
  have hnp : -p ∉ d := by
    intro h
    have ⟨c, hc, hpc, hall⟩ := ho (-p) h
    have hsat : satB σ c = false := by
      cases e : satB σ c with
      | false => rfl
      | true =>
        have ⟨m, hm, ht⟩ := anyB_iff.mp e
        exact absurd (List.Mem.tail _ (mem_of_memb ht)) (hall m hm)
    have := allC_iff.mp hpure c hc
    rw [hsat] at this
    simp only [Bool.false_or, Bool.not_eq_true'] at this
    exact memb_false_iff.mp this hpc
  exact ⟨falsified_drop hd hnp, origin_mono ho⟩

/-- Decision step: the clause of a child that does not mention the decision literal is
already falsified by the parent's assignment. -/
theorem decision_drop {σ : PA} {x : Int} {d : List Int} (hd : Falsified (x :: σ) d)
    (hx : -x ∉ d) : Falsified σ d := falsified_drop hd hx

theorem decision_res {f : List (List Int)} {σ : PA} {x : Int} {d1 d0 d : List Int}
    (hx : 0 < x) (hx2 : -x ∉ σ)
    (h1 : Falsified (x :: σ) d1) (o1 : Origin f (x :: σ) d1)
    (h0 : Falsified (-x :: σ) d0) (o0 : Origin f (-x :: σ) d0)
    (hr : resolve d1 d0 x = some d) : Falsified σ d ∧ Origin f σ d := by
  constructor
  · intro y hy
    cases mem_resolve hr with
    | inl h =>
      -- x ∈ d1 is impossible: it would be false under x :: σ
      have ⟨hxd, _, _⟩ := h
      rcases List.mem_cons.mp (h1 x hxd) with e | h
      · omega
      · exact absurd h hx2
    | inr h =>
      have ⟨_, _, hall⟩ := h
      cases hall y hy with
      | inl h =>
        rcases List.mem_cons.mp (h1 y h.1) with e | h'
        · exact absurd (by omega) h.2
        · exact h'
      | inr h =>
        rcases List.mem_cons.mp (h0 y h.1) with e | h'
        · exact absurd (by omega) h.2
        · exact h'
  · intro y hy
    cases mem_resolve hr with
    | inl h =>
      have ⟨_, _, hall⟩ := h
      cases hall y hy with
      | inl h => exact origin_mono o1 y h.1
      | inr h => exact origin_mono o0 y h.1
    | inr h =>
      have ⟨_, _, hall⟩ := h
      cases hall y hy with
      | inl h => exact origin_mono o1 y h.1
      | inr h => exact origin_mono o0 y h.1

/-! ## Correctness of `search` -/

/-- Satisfied clause and model invariant for `sat` results. -/
def SatOK (f : List (List Int)) (σ : PA) : Prop := Consistent σ ∧ allC (satB σ) f = true

/-- The main invariant (Theorem of the Phase 7 note): a closed result's tree computes
its clause, which is falsified by the incoming assignment and has its origin in input
clauses that assignment does not satisfy. -/
theorem search_correct (f : List (List Int)) :
    ∀ (k : Nat) (σ : PA), Consistent σ →
      (∀ t d, search f k σ = .closed t d → t.clause f = some d ∧ Falsified σ d ∧ Origin f σ d) ∧
      (∀ a, search f k σ = .sat a → SatOK f a)
  | 0, σ, _ => by simp [search]
  | k + 1, σ, hσ => by
    have ih := fun τ hτ => search_correct f k τ hτ
    constructor
    · intro t d h
      unfold search at h
      split at h
      next i c hfind =>
        -- conflict leaf
        simp only [Outcome.closed.injEq] at h
        obtain ⟨rfl, rfl⟩ := h
        have ⟨hfals, hnth⟩ := findClause_spec0 hfind
        have hF : Falsified σ c := fun l hl => mem_of_memb (allB_iff.mp hfals l hl)
        refine ⟨hnth, hF, fun l hl => ⟨c, nth_mem hnth, hl, fun m hm => ?_⟩⟩
        exact not_mem_of_neg_mem hσ (hF m hm)
      next =>
        split at h
        next => cases h
        next =>
          split at h
          next i c hfind =>
            have ⟨_, hnth⟩ := findClause_spec0 hfind
            split at h
            next l hunit =>
              have ⟨hl, hl0, hl1, hl2, hc⟩ := unitLit_spec hunit
              have hσ' := consistent_cons hσ hl0 hl1 hl2
              have ⟨ihc, _⟩ := ih (l :: σ) hσ'
              split at h
              next t' d' hrec =>
                have ⟨htc, hdf, hdo⟩ := ihc t' d' hrec
                split at h
                next =>
                  split at h
                  next d'' hres =>
                    simp only [Outcome.closed.injEq] at h
                    obtain ⟨rfl, rfl⟩ := h
                    have ⟨hF, hO⟩ := lemmaU hσ (nth_mem hnth) hl0 hl1 hl2 hc hdf hdo hres
                    refine ⟨?_, hF, hO⟩
                    simp only [PTree.clause, if_pos (absI_pos hl0), htc, hnth, hres]
                  next => cases h
                next hnot =>
                  simp only [Outcome.closed.injEq] at h
                  obtain ⟨rfl, rfl⟩ := h
                  have hnd : -l ∉ d' := memb_false_iff.mp (by simpa using hnot)
                  exact ⟨htc, falsified_drop hdf hnd, origin_mono hdo⟩
              next o hno =>
                exact (hno _ _ h).elim
            next => cases h
          next =>
            split at h
            next p hpure =>
              have ⟨hp, hpm⟩ := firstWith_spec hpure
              have ⟨hp0, hp1, hp2⟩ := mem_allUnassigned hpm
              have ⟨ihc, _⟩ := ih (p :: σ) (consistent_cons hσ hp0 hp1 hp2)
              have ⟨htc, hdf, hdo⟩ := ihc t d h
              exact ⟨htc, lemmaP hp hdf hdo⟩
            next =>
              split at h
              next => cases h
              next l rest hl =>
                have hlm : l ∈ allUnassigned σ f := by rw [hl]; exact List.Mem.head _
                have ⟨hl0, hl1, hl2⟩ := mem_allUnassigned hlm
                have hx := absI_pos hl0
                have ⟨hx1, hx2⟩ := absI_unassigned hl1 hl2
                have hσ1 := consistent_cons hσ (by omega) hx1 hx2
                have hσ0 := consistent_cons hσ (by omega) hx2 (by rw [Int.neg_neg]; exact hx1)
                have ⟨ihc1, _⟩ := ih (absI l :: σ) hσ1
                have ⟨ihc0, _⟩ := ih (-(absI l) :: σ) hσ0
                split at h
                next t1 d1 hrec1 =>
                  have ⟨htc1, hdf1, hdo1⟩ := ihc1 t1 d1 hrec1
                  split at h
                  next =>
                    split at h
                    next t0 d0 hrec0 =>
                      have ⟨htc0, hdf0, hdo0⟩ := ihc0 t0 d0 hrec0
                      split at h
                      next =>
                        split at h
                        next d2 hres =>
                          simp only [Outcome.closed.injEq] at h
                          obtain ⟨rfl, rfl⟩ := h
                          have ⟨hF, hO⟩ :=
                            decision_res hx hx2 hdf1 hdo1 hdf0 hdo0 hres
                          refine ⟨?_, hF, hO⟩
                          simp only [PTree.clause, if_pos hx, htc1, htc0, hres]
                        next => cases h
                      next hnot =>
                        simp only [Outcome.closed.injEq] at h
                        obtain ⟨rfl, rfl⟩ := h
                        have hnd : -(-(absI l)) ∉ d0 := by
                          rw [Int.neg_neg]; exact memb_false_iff.mp (by simpa using hnot)
                        exact ⟨htc0, falsified_drop hdf0 hnd, origin_mono hdo0⟩
                    next o hno =>
                      exact (hno _ _ h).elim
                  next hnot =>
                    simp only [Outcome.closed.injEq] at h
                    obtain ⟨rfl, rfl⟩ := h
                    have hnd : -(absI l) ∉ d1 := memb_false_iff.mp (by simpa using hnot)
                    exact ⟨htc1, falsified_drop hdf1 hnd, origin_mono hdo1⟩
                next o hno =>
                  exact (hno _ _ h).elim
    · intro a h
      unfold search at h
      split at h
      next => cases h
      next =>
        split at h
        next hall =>
          simp only [Outcome.sat.injEq] at h
          subst h
          exact ⟨hσ, hall⟩
        next =>
          split at h
          next i c hfind =>
            split at h
            next l hunit =>
              have ⟨_, hl0, hl1, hl2, _⟩ := unitLit_spec hunit
              have ⟨_, ihs⟩ := ih (l :: σ) (consistent_cons hσ hl0 hl1 hl2)
              split at h
              next =>
                split at h
                next =>
                  split at h
                  next => cases h
                  next => cases h
                next => cases h
              next o hno => exact ihs a h
            next => cases h
          next =>
            split at h
            next p hpure =>
              have ⟨_, hpm⟩ := firstWith_spec hpure
              have ⟨hp0, hp1, hp2⟩ := mem_allUnassigned hpm
              exact (ih (p :: σ) (consistent_cons hσ hp0 hp1 hp2)).2 a h
            next =>
              split at h
              next => cases h
              next l rest hl =>
                have hlm : l ∈ allUnassigned σ f := by rw [hl]; exact List.Mem.head _
                have ⟨hl0, hl1, hl2⟩ := mem_allUnassigned hlm
                have hx := absI_pos hl0
                have ⟨hx1, hx2⟩ := absI_unassigned hl1 hl2
                have hσ1 := consistent_cons hσ (by omega) hx1 hx2
                have hσ0 := consistent_cons hσ (by omega) hx2 (by rw [Int.neg_neg]; exact hx1)
                split at h
                next =>
                  split at h
                  next =>
                    split at h
                    next =>
                      split at h
                      next =>
                        split at h
                        next => cases h
                        next => cases h
                      next => cases h
                    next o hno => exact (ih _ hσ0).2 a h
                  next => cases h
                next o hno => exact (ih _ hσ1).2 a h

/-! ## Flattening a proof tree into certificate steps -/

def PTree.size : PTree → Nat
  | .leaf _ => 1
  | .res a b _ => a.size + b.size + 1

/-- Steps of a tree whose lines start at index `off`; the root is the last line. -/
def PTree.steps : PTree → Nat → List Step
  | .leaf i, _ => [.input i]
  | .res a b x, off =>
    a.steps off ++ b.steps (off + a.size) ++
      [.resolve (off + a.size - 1) (off + a.size + b.size - 1) x]

theorem PTree.size_pos : ∀ t : PTree, 0 < t.size
  | .leaf _ => by simp [PTree.size]
  | .res _ _ _ => by simp [PTree.size]

theorem runA_append (fa : Array (List Int)) :
    ∀ (s1 s2 : List Step) (acc : Array (List Int)),
      runA fa (s1 ++ s2) acc = (runA fa s1 acc).bind (runA fa s2)
  | [], _, _ => by simp [runA]
  | s :: ss, s2, acc => by
    simp only [List.cons_append, runA]
    split
    next c _ => exact runA_append fa ss s2 (acc.push c)
    next => rfl

theorem nth_eq_getElem? {α : Type} : ∀ (l : List α) (i : Nat), nth l i = l[i]?
  | [], _ => by simp [nth]
  | _ :: _, 0 => by simp [nth]
  | _ :: as, i + 1 => by simp [nth, nth_eq_getElem? as i]

/-- Running the steps of a tree appends its lines and ends with the tree's clause. -/
theorem runA_steps (f : List (List Int)) :
    ∀ (t : PTree) (off : Nat) (acc : Array (List Int)) (d : List Int),
      acc.size = off → t.clause f = some d →
      ∃ acc', runA f.toArray (t.steps off) acc = some acc' ∧ acc'.size = off + t.size ∧
        acc'[off + t.size - 1]? = some d ∧ ∀ j, j < off → acc'[j]? = acc[j]?
  | .leaf i, off, acc, d, hsize, hcl => by
    simp only [PTree.clause] at hcl
    refine ⟨acc.push d, ?_, ?_, ?_, ?_⟩
    · simp only [PTree.steps, runA, stepClauseA, List.getElem?_toArray,
        ← nth_eq_getElem?, hcl]
    · simp [PTree.size, hsize]
    · simp only [PTree.size, Array.getElem?_push]
      rw [if_pos (by omega)]
    · intro j hj
      rw [Array.getElem?_push, if_neg (by omega)]
  | .res a b x, off, acc, d, hsize, hcl => by
    simp only [PTree.clause] at hcl
    split at hcl
    next hx =>
      split at hcl
      next c e hca hcb =>
        obtain ⟨acc1, h1, hs1, hl1, hp1⟩ := runA_steps f a off acc c hsize hca
        obtain ⟨acc2, h2, hs2, hl2, hp2⟩ := runA_steps f b (off + a.size) acc1 e hs1 hcb
        have ha := a.size_pos
        have hb := b.size_pos
        have hc2 : acc2[off + a.size - 1]? = some c := by
          rw [hp2 _ (by omega)]; exact hl1
        refine ⟨acc2.push d, ?_, ?_, ?_, ?_⟩
        · rw [PTree.steps, runA_append, runA_append, h1, Option.some_bind, h2, Option.some_bind]
          simp only [runA, stepClauseA, if_pos hx, hc2, hl2, hcl]
        · simp [PTree.size, hs2]; omega
        · simp only [PTree.size, Array.getElem?_push]
          rw [if_pos (by omega)]
        · intro j hj
          rw [Array.getElem?_push, if_neg (by omega), hp2 _ (by omega), hp1 _ hj]
      next => cases hcl
    next => cases hcl

/-- A tree deriving the empty clause flattens to a certificate `checkFast` accepts. -/
theorem steps_checkFast {f : List (List Int)} {t : PTree} (h : t.clause f = some []) :
    checkFast f (t.steps 0) = true := by
  obtain ⟨acc, hrun, hs, hl, _⟩ := runA_steps f t 0 #[] [] rfl h
  unfold checkFast
  rw [hrun]
  simp only
  rw [hs]
  simp only [Nat.zero_add] at hl ⊢
  rw [hl]

/-! ## End-to-end statements -/

/-- Depth bound: each level of the search assigns a literal that is unassigned and occurs
in `f`, so the total number of literal occurrences plus one suffices on every branch. The
theorems below do not depend on this choice: an exhausted search answers `unknown`. -/
def fuel (f : List (List Int)) : Nat := f.foldl (fun n c => n + c.length) 0 + 1

def solve (f : List (List Int)) : Outcome := search f (fuel f) []

theorem consistent_nil : Consistent [] := by intro l h; cases h

/-- **UNSAT answers are certified**: the flattened proof tree is accepted by `checkFast`,
so (by `checkFast_sound`) no assignment satisfies `f`. -/
theorem solve_unsat_sound {f : List (List Int)} {t : PTree} {d : List Int}
    (h : solve f = .closed t d) :
    checkFast f (t.steps 0) = true ∧ ∀ a, cnfTrue a f = false := by
  have ⟨htc, hfal, _⟩ := (search_correct f (fuel f) [] consistent_nil).1 t d h
  have hd : d = [] := by
    cases d with
    | nil => rfl
    | cons l _ => exact absurd (hfal l (List.Mem.head _)) (by intro h; cases h)
  subst hd
  have hc := steps_checkFast htc
  exact ⟨hc, checkFast_sound hc⟩

/-- The total assignment that makes the literals of `σ` true (other variables false). -/
def toAssign (σ : PA) : Assignment := fun v => memb (Int.ofNat v) σ

theorem litTrue_toAssign {σ : PA} (hσ : Consistent σ) {l : Int} (hl : l ∈ σ) :
    litTrue (toAssign σ) l = true := by
  have hl0 : l ≠ 0 := by
    intro e; subst e; exact hσ 0 hl (by simpa using hl)
  unfold litTrue toAssign
  split
  next hpos =>
    have : (Int.ofNat l.natAbs) = l := Int.natAbs_of_nonneg (by omega)
    rw [this]; exact memb_of_mem hl
  next hneg =>
    have : (Int.ofNat l.natAbs) = -l := Int.ofNat_natAbs_of_nonpos (by omega)
    rw [this]
    simp only [Bool.not_eq_true']
    exact memb_false_iff.mpr (hσ l hl)

theorem cnfTrue_of_forall {a : Assignment} :
    ∀ {f : List (List Int)}, (∀ c, c ∈ f → clauseTrue a c = true) → cnfTrue a f = true
  | [], _ => rfl
  | c :: f, h => by
    simp only [cnfTrue, Bool.and_eq_true]
    exact ⟨h c (List.Mem.head _), cnfTrue_of_forall fun d hd => h d (List.Mem.tail _ hd)⟩

/-- **SAT answers are models.** -/
theorem solve_sat_sound {f : List (List Int)} {σ : PA} (h : solve f = .sat σ) :
    cnfTrue (toAssign σ) f = true := by
  have ⟨hσ, hall⟩ := (search_correct f (fuel f) [] consistent_nil).2 σ h
  apply cnfTrue_of_forall
  intro c hc
  have ⟨l, hl, ht⟩ := anyB_iff.mp (allC_iff.mp hall c hc)
  exact clauseTrue_of_mem hl (litTrue_toAssign hσ (mem_of_memb ht))

/-- Executable check used by the examples and by `pnpsolve`. -/
def certifies (f : List (List Int)) : Bool :=
  match solve f with
  | .closed t _ => checkFast f (t.steps 0)
  | _ => false

example : certifies [[1], [-1]] = true := by decide
example : certifies [[1, 2], [-1, 2], [1, -2], [-1, -2]] = true := by decide
example : certifies [[1, 2], [-1, 2]] = false := by decide

end PnP

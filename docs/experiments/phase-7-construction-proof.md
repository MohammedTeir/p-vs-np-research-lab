# Phase 7 mathematical note — from DPLL search trees to resolution refutations

**Label: proven project-specific result.** The underlying idea, that DPLL search trees correspond to tree-like resolution refutations, is established folklore; see Beame, Kautz and Sabharwal, *JAIR* 22 (2004), and the literature note B3. What is proved here is that the construction is correct *for this repository's solver*, whose pure-literal rule is not a resolution inference and has to be handled separately (Lemma P).

## Setting

`solve_with_certificate` (`python/pnp_lab/certified.py`) runs the same search as `pnp_lab.solver.solve`. A search node v has an *incoming* assignment β_v: the parent's post-propagation assignment plus the decision literal (β_root = ∅). Propagation extends β_v to α_v by appending a trail of literals. Each trail literal ℓ carries either
- a **unit reason** R: an input clause with ℓ ∈ R such that every other literal of R is false under the assignment immediately before ℓ, or
- the tag **pure**: ℓ's complement occurs in no clause that is unsatisfied when ℓ is assigned (see Lemma P for the precise condition).

A node **closes** if propagation finds a *conflict clause* (an input clause falsified by the current assignment), or if it is a decision node on variable x whose two children (β ∪ {x}, then β ∪ {¬x}) both close.

For a clause D and a partial assignment σ, "σ falsifies D" means every literal of D is false under σ.

## Lemma U (unit unwinding)

Let σ·ℓ be an assignment in which ℓ was implied by unit reason R, and let D be falsified by σ·ℓ. Define D' = Res_{var ℓ}(D, R) if ¬ℓ ∈ D, and D' = D otherwise. Then σ falsifies D'.

*Proof.* If ¬ℓ ∉ D: ℓ is true, so D contains neither ℓ (it would be true) nor ¬ℓ. Every literal of D is over a variable other than var ℓ and is false under σ·ℓ, hence false under σ. If ¬ℓ ∈ D: ℓ ∈ R, so the resolution step is legal. Every literal of D \ {¬ℓ} is false under σ (as above), and every literal of R \ {ℓ} is false under σ by the definition of a unit reason. R cannot contain ¬ℓ: if it did, both ℓ and ¬ℓ would be unassigned literals of R before ℓ was assigned, and R would not be unit. So the resolvent (D \ {¬ℓ}) ∪ (R \ {ℓ}) is falsified by σ. ∎

## Lemma P (pure literals need no step)

Let p be assigned *pure* at assignment σ: among the unassigned literals of the clauses not satisfied by σ, p occurs and ¬p does not. Let D be any clause produced by the construction for the subtree, or the trail suffix, entered after p was assigned. Then ¬p ∉ D, and if σ·p·τ falsifies D, then σ·τ falsifies D.

*Proof.* Every clause the construction produces is a resolvent of, or equal to, *used* input clauses: conflict clauses and unit reasons appearing after p. A resolvent's literals are a subset of the union of its parents' literals. So it suffices that no used clause C contains ¬p. At the moment C is used it has no true literal: a conflict clause is entirely false, and a unit reason's only non-false literal is still unassigned. Along one branch the assignment only grows, so C had no true literal under σ either, i.e. C was not satisfied by σ. If ¬p ∈ C, then ¬p would be an unassigned literal of a clause not satisfied by σ (p is unassigned under σ), which contradicts purity. Hence ¬p ∉ D. Since D also contains no p (p is true under σ·p·τ and D is falsified), D does not mention var p, and σ·τ falsifies it. ∎

When the solver assigns several pure literals in one batch, purity of the later ones is computed relative to the same σ. Assigning the earlier ones only satisfies more clauses, so the argument applies to each literal of the batch.

## Theorem (correctness of the construction)

For every closed node v, the construction returns a certificate line whose clause D_v (i) is obtained from input clauses using only legal resolution steps and (ii) is falsified by β_v. Consequently, if the root closes, the final clause is falsified by β_root = ∅, i.e. D_root = ∅, and the extracted certificate is a resolution refutation.

*Proof by induction on the height of the closed subtree.*

- **Conflict leaf.** The conflict clause C is an input line and is falsified by α_v. Unwinding the trail from the last literal to the first applies Lemma U to unit literals and Lemma P to pure literals. After each step the clause is falsified by the shorter prefix. After the whole trail, it is falsified by β_v.
- **Decision node on x.** By induction, D_1 is falsified by α_v ∪ {x} and D_0 by α_v ∪ {¬x}. If ¬x ∈ D_1 and x ∈ D_0, the step Res_x(D_1, D_0) is legal, and its literals are those of D_1 and D_0 other than ¬x and x, all false under α_v. Otherwise, if ¬x ∉ D_1, then D_1 does not mention x at all (x is true, so x ∉ D_1), so α_v falsifies D_1. Symmetrically, if x ∉ D_0, then α_v falsifies D_0. The implementation checks these cases in that order. Then the trail of v is unwound exactly as in the leaf case, ending at a clause falsified by β_v.

At the root, falsified by ∅ means the clause has no literals. Pruning to the lines the final line depends on and renumbering in increasing order preserves "parents strictly earlier", and puts the empty clause on the last line, as the Phase 6 grammar requires. ∎

## Proposition (size bound)

The number of resolution lines is at most P + N_d. Here P is the number of propagation events the solver counts (unit plus pure, summed over all nodes) and N_d is the number of decision nodes, which equals the solver's `decisions` counter on UNSAT runs. The number of input lines is at most the number of clauses m. So the certificate has at most m + P + N_d lines.

*Proof.* Each unit trail literal triggers at most one resolution during unwinding (pure literals trigger none). Each decision node contributes at most one resolution when combining its children. Pruning only removes lines. ∎

This bound is linear in the search work *as counted by the solver*. It says nothing about the size of the shortest refutation, which can be exponentially smaller in general resolution (literature note C5). Certificates are tree-like in structure, except that identical input clauses are shared by reference.

## What this does not establish

- That the solver is correct on runs that were not certified. Each certificate covers exactly one formula.
- Any lower bound. Certificate sizes are upper bounds on *tree-like* refutation size for that formula, produced by one heuristic.
- Anything about P vs NP.

## Machine-checked version (Phase 11)

Lemma U, Lemma P, the decision combination and the flattening into the Phase 6 grammar are proved in Lean 4 for a Lean implementation of this construction (`lean/PnP/Construction.lean`: `lemmaU`, `lemmaP`, `decision_res`, `search_correct`, `solve_unsat_sound`). The formal proof states as an invariant (`Origin`) what the proof of Lemma P argues informally: every literal of a produced clause occurs in an input clause with no true literal under the current assignment. It also uses two hypotheses left implicit above: assignments are consistent, and assigned literals are nonzero. The Python implementation is not covered by that theorem. Its certificates continue to be checked run by run.


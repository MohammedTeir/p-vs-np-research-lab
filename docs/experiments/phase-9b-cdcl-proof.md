# Phase 9b mathematical note — DAG-like refutations from CDCL

**Label: proven project-specific result**, resting on established facts. It is well known that every clause learned by 1UIP conflict analysis is derivable by a *trivial resolution* chain from the conflict clause and reason clauses, and that CDCL runs therefore yield general (DAG-like) resolution refutations. See Beame, Kautz and Sabharwal, *JAIR* 22 (2004), and literature note B3. What is shown here is that the construction in `cpp/src/cdcl.cpp` is correct for this implementation. The implementation also checks every learned clause against its derivation at run time.

## Invariants

Every clause in the solver's database (input or learned) has a certificate line whose clause equals the database clause as a set. Every assigned non-decision literal ℓ has a reason R in the database with ℓ ∈ R, and every other literal of R false at an earlier trail position.

## Lemma A (conflict analysis)

Let C be falsified by the trail, with certificate line D = C. The analysis repeatedly takes the most recent current-level variable v marked in the working clause and, unless it is the last one (the UIP), sets D := Res_v(D, line(reason(v))).

*Claim:* each step is legal and keeps D falsified by the trail. Its result is the 1UIP clause together with possibly some level-0 literals.

*Proof.* The working clause contains ¬ℓ for the trail literal ℓ on v, because every literal in it is false. reason(v) contains ℓ, so Res_v is legal. The new literals come from reason(v) \ {ℓ}, which are false at earlier positions, so falsification is preserved and the newest marked current-level variable moves strictly backwards in the trail. Hence the loop terminates. When one current-level literal remains, the clause consists of ¬UIP, literals of lower non-zero levels, and level-0 literals. ∎

## Lemma B (level-0 unwinding)

Every level-0 literal is implied, by an input unit clause or a learned unit clause. Its reason contains, besides the implied literal, only literals that are false at earlier level-0 positions. Processing the level-0 trail from newest to oldest and resolving whenever ¬ℓ is in the clause removes every level-0 literal. Each step is legal by the same argument as in Lemma A, and a removed variable never reappears, because reasons only introduce older literals. ∎

So the learned clause's line equals exactly the learned clause, which the code checks. At a level-0 conflict, Lemmas A and B applied to the conflict clause alone give a clause with no literals at all, i.e. the empty clause.

## Theorem

If `solve_cdcl` returns UNSAT with `produce_certificate`, the extracted certificate is a resolution refutation in the Phase 6 grammar. *Proof:* every line is an input line or a legal resolution of earlier lines (Lemmas A and B; learned lines are created before any use). The final line is empty. Extraction keeps dependencies and renumbers in order. ∎

## Remarks

- A learned clause can be used many times. Its line is then referenced many times, which is what makes the certificate a DAG. Restarts and clause retention do not affect correctness. No clause is ever deleted.
- Tautological input clauses are never watched; they can be neither unit nor conflicting. Duplicate literals are removed. Neither changes satisfiability.
- No size bound is claimed. Each learned clause costs at most (number of current-level trail literals) + (number of level-0 literals) resolution steps.

# Phase 6 protocol — Resolution proof certificates

## Status

Protocol draft for Phase 6. Freeze this document before implementing the checker. Any later semantic change must be recorded with a rationale and corresponding test updates.

## 1. Research question

Given a CNF formula F and a proposed resolution refutation pi, can we validate pi as a sound derivation of the empty clause using work polynomial in the encoded input and certificate length?

This is a certificate-verification question. It is deliberately narrower than solving SAT or resolving P versus NP.

## 2. Mathematical objects

A variable is a positive integer. A literal is a signed nonzero integer: positive i denotes x_i and negative -i denotes not-x_i. A clause is a finite set of literals. A CNF formula is a finite collection of clauses.

The empty clause, written {}, is false under every assignment. A tautological clause contains both i and -i and is true under every assignment.

For clauses A and B and pivot variable x, if x belongs to A and -x belongs to B, their resolvent is:
  (A \ {x}) union (B \ {-x}).

The symmetric orientation is also permitted. The pivot is a variable identifier, not a signed literal.

## 3. Certificate semantics

The certificate is an ordered sequence of lines. Each line is exactly one of:

- Input line: identifies an existing input-clause index.
- Resolution line: identifies two strictly earlier certificate-line indices and a pivot variable.

Certificate line indices are zero-based in the serialized representation unless the implementation chooses another convention before freeze; the chosen convention must be explicit and consistent.

For every resolution line, the checker must:
1. Confirm both parent indices exist and are strictly earlier than the current line.
2. Confirm the first parent contains either x or -x and the second contains its complement, in one of the permitted orientations.
3. Compute the resolvent from the actual parent clauses.
4. Compare it with the clause claimed by the certificate, if clauses are serialized on derived lines.
5. Reject malformed literals, zero, invalid variable identifiers, and invalid references.

The final certificate line must be the empty clause. A certificate ending in a nonempty clause is not a refutation.

The implemented JSON document has exactly one top-level field, `steps`, containing an array. Each step has one of these exact shapes:

```json
{
  "steps": [
    {"kind": "input", "clause": 0},
    {"kind": "input", "clause": 1},
    {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}
  ]
}
```

Input-clause indices and certificate-line indices are zero-based. Input references point to the original DIMACS clause order. A resolution step stores only its two earlier parent-line indices and positive pivot variable; the checker computes the resolvent itself, so a certificate cannot supply a false derived clause. Extra or missing fields are rejected.

The implementation normalizes clauses to sets of unique signed literals. Duplicate literals are removed. Tautological clauses are retained as valid clauses and are not silently simplified. Literal zero and variables outside the declared DIMACS range are rejected.

## 4. Core theorem and proof obligation

**Soundness theorem.** If the checker accepts a certificate pi for CNF formula F, then F is unsatisfiable.

Proof plan:
- Base case: every input line is a clause of F, hence is entailed by F.
- Inductive step: assume both parent clauses C and D are entailed by F. Every assignment satisfying F satisfies C and D. If it falsified the resolvent, it would falsify every non-pivot literal in C and D; because the parents contain complementary pivot literals, whichever truth value x has, one parent would be false. Contradiction. Thus F entails the resolvent.
- Final step: the empty clause is false under every assignment. Since F entails it, no assignment satisfies F.

The final written proof must spell out the assignment argument and all inference orientations.

**Completeness context.** Propositional resolution is refutation-complete: every unsatisfiable finite propositional CNF has a resolution refutation. This is established background, not a novel Phase 6 result. The implementation is not required to find such a refutation in polynomial time or produce a short one.

## 5. Complexity accounting

Let L be the total number of literal occurrences in the input formula, S the total number of literal occurrences written across certificate clauses (if derived clauses are serialized), and R the number of resolution steps.

The current checker stores normalized clauses as Python frozensets and derived clauses in an indexed list. Parent lookup is direct list indexing. Pivot membership and set union/difference use hash-set operations; their practical bounds are expected-time, not deterministic worst-case constant-time.

Let L be the total number of input literal occurrences and R the number of certificate lines. Each derived clause contains only literals inherited from input clauses, so its size is at most L. The checker therefore performs expected O(L + R*L) set-processing work and stores O(L + R*L) clause data, in addition to O(R) certificate metadata, under the usual expected hash-table model. The report must state this model explicitly; it must not advertise a deterministic worst-case linear bound for Python set operations. Parsing costs and integer bit lengths must be included in a more detailed implementation-level accounting.

## 6. Test strategy

- Unit tests for both pivot orientations.
- Tests for missing pivot, same-sign pivots, invalid/forward parent references, out-of-range input-clause references, empty parent clauses, duplicate literals, tautologies, and wrong claimed resolvents.
- Positive hand-constructed refutations, including the contradictory unit clauses (x) and (not-x).
- Bounded exhaustive generation of small CNFs and assignments to cross-check semantic UNSAT status.
- Mutation tests that alter a pivot, parent index, or final clause and must be rejected.

Important: a checker rejecting a proposed certificate means only that this certificate is invalid. It does not mean the formula is SAT. Failure to find a refutation is not a satisfiability result.

## 7. References to verify and cite in the research note

- J. A. Robinson, “A Machine-Oriented Logic Based on the Resolution Principle,” *Journal of the ACM* 12(1), 1965. Foundational resolution paper.
- S. A. Cook, “The Complexity of Theorem-Proving Procedures,” *Proceedings of the Third Annual ACM Symposium on Theory of Computing*, 1971. Foundational NP-completeness result.
- Do not add secondary references until author, title, venue, pages, and DOI are checked against a publisher or proceedings record.

The final bibliography must verify exact metadata and distinguish primary sources from explanatory references.

## 8. Claims this phase may make

- The checker accepts exactly certificates satisfying the implemented resolution-certificate grammar.
- Accepted certificates imply UNSAT, subject to the proved soundness theorem and correct implementation.
- Verification has the stated polynomial bound for the chosen encoding and data structures.
- Resolution refutations exist for all unsatisfiable propositional CNFs by the established completeness theorem.

## 9. Claims this phase must not make

- That the checker solves SAT.
- That every UNSAT formula has a polynomial-size resolution refutation.
- That polynomial-time certificate checking gives polynomial-time certificate discovery.
- That measured solver scaling proves a lower bound.
- That Phase 6 resolves P versus NP.

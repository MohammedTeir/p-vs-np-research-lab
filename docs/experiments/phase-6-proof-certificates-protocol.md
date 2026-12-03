# Phase 6 protocol — Resolution proof certificates

## Status

Protocol for the Phase 6 checker implementation. Any semantic change must be recorded with a rationale and corresponding test updates.

## 1. Research question

Given a CNF formula F and a proposed resolution refutation pi, can we validate pi as a sound derivation of the empty clause using work polynomial in the encoded input and certificate length?

This is a certificate-verification question. It is deliberately narrower than solving SAT or resolving P versus NP.

## 2. Mathematical objects

A variable is a positive integer. A literal is a signed nonzero integer: positive i denotes x_i and negative -i denotes not-x_i. A clause is a finite set of literals. A CNF formula is a finite collection of clauses.

The empty clause, written {}, is false under every assignment. A tautological clause contains both i and -i and is true under every assignment.

For clauses A and B and pivot variable x, if x belongs to A and -x belongs to B, their resolvent is:

  (A \\ {x}) union (B \\ {-x}).

The symmetric orientation is also permitted. The pivot is a variable identifier, not a signed literal.

## 3. Certificate semantics

The certificate is an ordered sequence of lines. Each line is exactly one of:

- Input line: identifies an existing input-clause index.
- Resolution line: identifies two strictly earlier certificate-line indices and a pivot variable.

Certificate line indices and input-clause indices are zero-based.

For every resolution line, the checker must:

1. Confirm both parent indices exist and are strictly earlier than the current line.
2. Confirm the parent clauses contain complementary occurrences of the specified positive pivot variable, in either permitted orientation.
3. Compute the resolvent from the actual parent clauses.
4. Reject malformed literals, zero, invalid variable identifiers, and invalid references.

The certificate does **not** serialize a claimed derived clause. The checker computes every resolvent itself; therefore there is no caller-supplied derived clause to compare against. The final certificate line must be the empty clause. A certificate ending in a nonempty clause is not a refutation.

The implemented JSON document has exactly one top-level field, `steps`, containing an array. The CLI rejects invalid JSON syntax, a non-object top-level value, missing or extra top-level fields, and a `steps` value that is not a valid ordered sequence. Each step has one of these exact shapes:

```json
{
  "steps": [
    {"kind": "input", "clause": 0},
    {"kind": "input", "clause": 1},
    {"kind": "resolve", "left": 0, "right": 1, "pivot": 1}
  ]
}
```

Input references point to the original DIMACS clause order. A resolution step stores only its two earlier parent-line indices and positive pivot variable. Extra or missing fields are rejected.

The implementation normalizes clauses to sets of unique signed literals. Duplicate literals are removed. Tautological clauses are retained as valid clauses and are not silently simplified. Literal zero and variables outside the declared DIMACS range are rejected.

## 4. Core theorem and proof obligation

**Soundness theorem.** If the checker accepts a certificate pi for CNF formula F, then F is unsatisfiable.

Proof:

- **Base case:** every input line is checked against an actual clause of F, hence F entails that line.
- **Inductive step:** assume both parent clauses C and D are entailed by F. Every assignment satisfying F satisfies C and D. Write the parents, in one permitted orientation, as C' OR x and D' OR not-x. If an assignment falsified the resolvent C' OR D', all literals in C' and D' would be false. If x were false, C would be false; if x were true, D would be false. Either case contradicts satisfaction of both parents. Thus F entails the computed resolvent. The other pivot orientation is symmetric.
- **Final step:** acceptance requires the last computed clause to be empty. The empty clause is false under every assignment. Since F entails it, F has no satisfying assignment.

The full proof and implementation correspondence are recorded in [phase-6-resolution-soundness.md](phase-6-resolution-soundness.md).

**Completeness context.** Propositional resolution is refutation-complete: every unsatisfiable finite propositional CNF has a resolution refutation. This is established background, not a novel Phase 6 result. The implementation is not required to find such a refutation in polynomial time or produce a short one.

## 5. Complexity accounting

Let L be the total number of literal occurrences in the input formula and R the number of certificate lines. The checker stores normalized input clauses and derived clauses as Python frozensets, with certificate lines in an indexed list. Parent lookup is direct list indexing. Pivot membership and set union/difference use hash-set operations; their practical bounds are expected-time, not deterministic worst-case constant-time.

Every derived clause contains only literals inherited from its two parent clauses, and therefore has at most L distinct literals. Under the usual expected hash-table model, the checker performs O(L + R*L) set-processing work and stores O(L + R*L) clause data, in addition to O(R) certificate metadata. This is a bound in terms of the input literal count and certificate length, not a claim that every UNSAT formula has a short certificate. This bound starts after parsing and treats literal identifiers as machine-sized integers. DIMACS/JSON parsing, integer bit lengths, and serialization are not yet included in a complete bit-complexity accounting; that remains an explicit limitation. The CLI parses the full JSON document before checking, so total end-to-end resource use also depends on the serialized certificate size.

## 6. Test coverage and remaining test opportunities

The current automated tests cover:

- Both pivot orientations.
- A contradictory pair of unit clauses and an input empty clause.
- Duplicate-literal normalization.
- Invalid or missing complementary pivot occurrences, out-of-range and zero pivots, boolean pivots, and invalid parent indices.
- Out-of-range input-clause references and a nonempty final clause.
- Unknown step kinds, extra fields, invalid literals, and invalid variable counts.
- Bounded exhaustive semantic cross-checking for two-variable CNFs, with test-only closure construction for UNSAT instances.
- A tautological-parent resolution inference whose tautological resolvent is retained, followed by an independent refutation.
- CLI rejection of malformed JSON syntax, non-object top-level payloads, non-array `steps`, and unexpected top-level fields.

Mutation-based certificate rejection remains a useful future hardening opportunity; it is not claimed as current coverage.

Important: a checker rejecting a proposed certificate means only that this certificate is invalid. It does not mean the formula is SAT. Failure to find a refutation is not a satisfiability result.

## 7. References

1. J. A. Robinson, “A Machine-Oriented Logic Based on the Resolution Principle,” *Journal of the ACM*, 12(1), 23–41, January 1965. DOI: [10.1145/321250.321253](https://doi.org/10.1145/321250.321253). Foundational paper introducing the resolution principle and proving completeness for the presented first-order proof system.
2. S. A. Cook, “The Complexity of Theorem-Proving Procedures,” in *Proceedings of the Third Annual ACM Symposium on Theory of Computing (STOC ’71)*, 151–158, 1971. DOI: [10.1145/800157.805047](https://doi.org/10.1145/800157.805047). Foundational complexity result; it is not a proof-complexity lower bound for the resolution certificates implemented here.

Bibliographic metadata (authors, title, venue, volume/issue where applicable, pages, year, and DOI) was checked against the ACM publication records and corroborating bibliographic records. These references provide historical context; the checker soundness theorem is proved directly in the accompanying mathematical note.

## 8. Claims this phase may make

- The checker accepts exactly certificates satisfying the implemented resolution-certificate grammar.
- Accepted certificates imply UNSAT, subject to the proved soundness theorem and correct implementation.
- Verification has the stated expected polynomial bound for the chosen encoding and data structures.
- Resolution refutations exist for all unsatisfiable propositional CNFs by the established completeness theorem.

## 9. Claims this phase must not make

- That the checker solves SAT.
- That every UNSAT formula has a polynomial-size resolution refutation.
- That polynomial-time certificate checking gives polynomial-time certificate discovery.
- That measured solver scaling proves a lower bound.
- That Phase 6 resolves P versus NP.


## 10. Deliberate implementation boundary

This phase implements certificate *verification* and a JSON input format only. It does not implement a resolution-proof search procedure, a certificate generator, or a canonical certificate writer. Test-only closure construction for tiny formulas is not part of the production CLI and must not be described as a practical proof-discovery algorithm.

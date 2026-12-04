# Phase 6 mathematical note — Soundness of the resolution checker

## Definitions

A Boolean assignment maps each variable to either true or false. A positive literal x is true when x is assigned true; a negative literal not-x is true when x is assigned false.

A clause is a disjunction of its literals. The empty clause has no literals and is false under every assignment. A CNF formula is a conjunction of clauses.

Suppose parent clauses A and B contain complementary pivot literals x and not-x, respectively. Their resolvent is:

`Res_x(A, B) = (A \\ {x}) union (B \\ {not-x})`.

The symmetric orientation is equivalent.

A resolution certificate is a finite ordered sequence. Each line is either an input clause of F or the resolvent of two strictly earlier lines. A refutation ends with the empty clause.

## Lemma — Resolution preserves semantic consequence

For every pair of clauses A and B containing complementary pivot literals, every assignment satisfying both A and B also satisfies their resolvent.

### Proof

Write A = A' OR x and B = B' OR not-x, where A' and B' contain all non-pivot literals. The resolvent is A' OR B'.

Assume an assignment satisfies both parent clauses. Suppose, for contradiction, that it falsifies the resolvent. Then every literal in A' and every literal in B' is false.

There are two cases:

1. If x is false, then every literal in A' is false and x is false. Thus A is false, contradicting the assumption that A is satisfied.
2. If x is true, then every literal in B' is false and not-x is false. Thus B is false, again a contradiction.

Therefore the assignment must satisfy the resolvent. The argument is symmetric if the parents present the pivot in the opposite order. This proof also covers tautological parent or resolvent clauses: the semantic implication remains valid.

## Theorem — Soundness of accepted certificates

If `verify_resolution_refutation(F, n_vars, proof)` accepts, then F is unsatisfiable, assuming the implementation follows the specified certificate semantics.

### Proof by induction on certificate-line index

Let C_i be the clause computed by the checker for line i.

**Base case.** If line i is an input line, the checker verifies that its index refers to an actual clause of F. Hence F entails C_i.

**Inductive step.** Suppose line i is a resolution line with parents C_j and C_k, where j and k are strictly less than i. By the induction hypothesis, F entails both parent clauses. Every assignment satisfying F therefore satisfies both parents. By the resolution-preservation lemma, it satisfies their computed resolvent C_i. Hence F entails C_i.

By induction, F entails every clause computed by the checker. Acceptance additionally requires the final clause to be empty. Since the empty clause is false under every assignment, no assignment can satisfy F. Therefore F is unsatisfiable. QED.

## What this theorem does not establish

- It does not show that a resolution refutation can be found efficiently.
- It does not bound the length of the shortest resolution refutation by a polynomial.
- It does not prove that the checker accepts a certificate for every UNSAT formula; that is the separate completeness theorem for the resolution proof system, together with conformance of the certificate grammar.
- It does not resolve P versus NP.

## Implementation correspondence

The checker uses the actual input clauses for input lines, checks that both resolution parents are earlier lines, checks for complementary occurrences of the positive pivot variable, computes the resolvent itself, and requires the last computed clause to be empty. It does not trust a caller-supplied derived clause.

Tests provide evidence that the implementation follows these rules on covered cases; they are not a replacement for the mathematical proof above or for independent code review.

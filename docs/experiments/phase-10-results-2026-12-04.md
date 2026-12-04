# Phase 10 results — machine-checked soundness of the resolution checker (2026-12-04)

Source: CI run 47379674704, job "Lean 4 soundness proof and differential check (Phase 10)", commit 0e0504b. Toolchain `leanprover/lean4:v4.15.0`, Lean core only.

## 1. Formal result

`lean/PnP/Resolution.lean` proves

```lean
theorem check_sound {f : List (List Int)} {p : List Step} (h : check f p = true)
    (a : Assignment) : cnfTrue a f = false
```

`lake build` type-checks it. `#print axioms PnP.check_sound` reports `[propext, Quot.sound]`: no `sorryAx` and no project-specific axiom. *(Proven project-specific result, machine-checked. It restates the standard soundness of resolution for this project's concrete checker. No novelty is claimed.)*

Proof structure, mirroring the paper proof of Phase 6:

| Lean lemma | Paper counterpart |
|---|---|
| `litTrue_neg` | a literal and its negation take opposite values |
| `remove_append_sound` | resolution rule soundness; pivot membership is not needed for this direction |
| `resolve_sound` | soundness of both pivot orientations (cf. Lemma L1) |
| `stepClause_sound` | input lines are true in every model; resolution lines by the rule |
| `run_sound` | induction over certificate lines: every derived line is true in every model of `f` |
| `check_sound` | the empty final line cannot be true, so `f` has no model |

Seven kernel-evaluated examples (`by decide`) confirm that the checker accepts a two-line refutation in both orientations and rejects a wrong pivot, a negative pivot, a forward reference, a non-empty final line, and the empty certificate. So the theorem is not vacuously true of a checker that rejects everything.

## 2. Differential check (Lean executable vs Python checker)

`pnpcheck` runs `PnP.check` itself, the function the theorem is about.

| Corpus | Certificates | Cases incl. mutations | Python accepts | Lean accepts | Disagreements |
|---|---:|---:|---:|---:|---:|
| Phase 5 UNSAT rows (re-certified) + PHP 2–7 | 74 | 814 | 75 | 75 | **0** |

The 75 accepted cases are the 74 originals plus one `random_input_clause` mutation that happens to remain a valid refutation. Mutation kinds: drop last line, empty certificate, shifted pivot, negated pivot, self-reference, random right parent, pivot out of range, random input clause, input index out of range, appended input line. *(Experimentally observed. Agreement on this corpus is evidence, not a proof, that the Python checker implements the Lean model.)*

## 3. What this changes

Before this phase, every certified UNSAT result rested on (i) a paper proof that the checking procedure is sound and (ii) the Python implementation being that procedure. Point (i) is now machine-checked. Point (ii) is supported by the differential test above. The C++ solver's UNSAT claims are still uncertified (Phase 9).

## 4. Limitations

See `PHASE.md`: unverified parsers and JSON conversion; list-versus-set representation; quadratic executable; the Phase 7 producer is not formalised.

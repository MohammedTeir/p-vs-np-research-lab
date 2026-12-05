# Phase 9c mathematical note — from LRAT hint chains to resolution certificates

**Label: proven project-specific result**, resting on established facts. It is well known that a RUP step whose unit-propagation chain is given explicitly can be replayed as a *trivial resolution* derivation (Beame–Kautz–Sabharwal 2004, literature note B3; Cruz-Filipe et al. 2017, note G). What is shown here is that the procedure `lrat_to_resolution` in `python/pnp_lab/lrat.py` is correct for this implementation. That includes its one non-standard feature: later lemmas use the *derived* clause, which may be strictly smaller than the stated one.

The converter is outside the trusted base. Its output is an ordinary Phase 6 certificate. The Python checker re-checks it, and so can the Lean checker `checkFast`, whose soundness is machine-checked. Soundness of an UNSAT verdict therefore never depends on this note. The note is needed for **completeness**: every proof that a standard LRAT checker accepts is converted (Theorem 1).

## 1. Definitions

Literals, clauses (finite sets of literals) and formulas are as in the Phase 6 protocol. A *partial assignment* α is a consistent set of literals. A literal ℓ is *true* under α if ℓ ∈ α, *false* if ¬ℓ ∈ α, and *unassigned* otherwise. For a clause C, ¬C := {¬ℓ : ℓ ∈ C}. This is a partial assignment iff C is not a tautology.

**RUP step with hints.** Let C be a non-tautological clause and D₁, …, D_k clauses. Put α₀ := ¬C. The hint sequence is *valid* if there is j ≤ k such that

- for every i < j, D_i has no true literal under α_{i−1} and exactly one unassigned literal u_i, and α_i := α_{i−1} ∪ {u_i};
- D_j has every literal false under α_{j−1} (the *conflict*).

Hints after D_j are ignored. This is the RUP semantics of LRAT addition lines (Cruz-Filipe et al. 2017), restricted to non-negative hints.

**Reference checker** (`check_lrat`). It keeps a map from identifiers to the *stated* clauses S_id. Input clauses get identifiers 1..m. For each addition line `id C 0 hints 0` it checks that id > m and that id exceeds every earlier addition identifier. A tautological C is accepted without hints. Otherwise it requires the hints, looked up in the map, to be a valid hint sequence for C. It then stores S_id := C. Deletion lines remove identifiers, and removing an inactive one is an error. It accepts at the first stored empty clause.

**Converter** (`lrat_to_resolution`). It does the same, but stores for each identifier a clause W_id and a certificate line. For an input clause, W_id = S_id. For a tautological lemma it stores W_id := C with no line; such a clause is never usable as a hint (Remark 1). For a non-tautological lemma it evaluates the hints on the *derived* clauses W_h and, if they are valid, builds the chain of Lemma 1 below. It accepts at the first derived empty clause.

**Remark 1.** A tautology T ∋ x, ¬x is never unit or conflicting under a partial assignment. If x is assigned, one of x, ¬x is true. If x is unassigned, both are unassigned. So both procedures reject any hint that refers to a tautology, and skipping its derivation loses nothing.

## 2. Lemma 1 (one RUP step)

*Let D₁, …, D_j be a valid hint sequence for the non-tautological clause C, with units u₁, …, u_{j−1}. Define W⁽ʲ⁾ := D_j. For i = j−1 down to 1, put W⁽ⁱ⁾ := Res_{|u_i|}(W⁽ⁱ⁺¹⁾, D_i) if ¬u_i ∈ W⁽ⁱ⁺¹⁾, and W⁽ⁱ⁾ := W⁽ⁱ⁺¹⁾ otherwise. Then:*

1. *every literal of W⁽ⁱ⁾ is false under α_{i−1}, for 1 ≤ i ≤ j;*
2. *each resolution is legal, and its pivot orientation is unique;*
3. *W := W⁽¹⁾ ⊆ C.*

*Proof.* (1), by downward induction. For i = j it is the conflict condition. Assume it for i + 1, so every literal of W⁽ⁱ⁺¹⁾ is false under α_i = α_{i−1} ∪ {u_i}. The only literal that is false under α_i but not under α_{i−1} is ¬u_i. Hence W⁽ⁱ⁺¹⁾ \ {¬u_i} is false under α_{i−1}. By the unit condition, D_i \ {u_i} is false under α_{i−1}. W⁽ⁱ⁾ is contained in the union of these two sets, so it is false under α_{i−1}.

(2) When the resolution is performed, ¬u_i ∈ W⁽ⁱ⁺¹⁾ and u_i ∈ D_i. Also u_i ∉ W⁽ⁱ⁺¹⁾, because u_i is true under α_i while W⁽ⁱ⁺¹⁾ is false under it. And ¬u_i ∉ D_i, because ¬u_i is unassigned under α_{i−1} and u_i is the only unassigned literal of D_i. So exactly one orientation of the Phase 6 rule applies, and both checkers compute exactly W⁽ⁱ⁾. The Lean `resolve` is order-sensitive only in which orientation it tries first, and its result is duplicate-free (audit A-16), so as a set it is the same.

(3) By (1) with i = 1, every ℓ ∈ W is false under α₀ = ¬C, i.e. ¬ℓ ∈ ¬C, i.e. ℓ ∈ C. ∎

The code processes `trail` in reverse and resolves only when `-unit in work`, which is exactly this definition. It also asserts W ⊆ C at run time.

## 3. Lemma 2 (strengthened clauses only shorten chains)

*Let α be a partial assignment, and let W ⊆ S be clauses such that S has no true literal and at most one unassigned literal under α. Then W has no true literal. If S is conflicting, so is W. If S is unit with literal u, then W is either unit with the same literal u or conflicting.*

*Proof.* The literals of W are among those of S, so W has no true literal, and its unassigned literals are among those of S. ∎

## 4. Theorem 1 (completeness and soundness)

*(a) If `check_lrat` accepts an LRAT proof P of F, then `lrat_to_resolution` returns a certificate for P.*
*(b) Every certificate it returns is accepted by the Phase 6 checker, and therefore F is unsatisfiable.*

*Proof.* Invariant (I), maintained line by line on the common prefix that both procedures process: the two maps have the same identifiers; W_id ⊆ S_id for every identifier; and the converter's certificate line for id (if any) computes exactly W_id.

Deletions and the identifier checks are identical in both procedures, so they preserve (I). Take an addition with a non-tautological lemma C that the reference accepts. Run both hint loops side by side. By Lemma 2 and induction over the hints, as long as the converter has not met a conflict, both have the same partial assignment. Every hint that the reference accepts as unit is unit or conflicting for the converter, and the reference's conflict is a conflict for the converter. So the converter reaches a conflict no later than the reference and rejects nothing that the reference accepts. Its trail is a prefix of the reference's trail. By Lemma 1, the clause it stores satisfies W ⊆ C = S_id. The new resolution lines compute it, because their parents' lines compute the W's of the hints by (I), and Lemma 1(2) applies. Tautological lemmas store W = S. Hence (I) holds after every line.

When the reference stores an empty clause, the converter stores some W ⊆ ∅, so it has stopped at this line or earlier. This proves (a).

For (b): every line the converter emits is an input line or a resolution line whose parents are earlier lines, and the final line computes an empty W. Pruning keeps the dependencies and renumbers them in order, as in Phase 9b. The Phase 6 checker accepts, and Phase 6 soundness (or `checkFast_sound`) gives UNSAT. ∎

**What the converter may accept beyond the reference.** Once some lemma has been strengthened (W ≠ S), a later chain can reach its conflict before a hint that the reference rejects, or the empty clause can appear early. The converter then accepts proofs that the reference rejects. This is not a soundness issue: what is accepted is the resolution certificate, which is checked independently. Without strengthening, both procedures run identically. The fuzz test asserts exactly this dichotomy (`test_fuzz_converter_against_reference_and_brute_force`).

## 5. RAT steps are out of scope, by necessity

A RAT lemma is in general *not* implied by the current clause set; RAT only preserves satisfiability. A resolution derivation only ever produces implied clauses, so no resolution chain can derive a non-implied RAT lemma. Beyond individual lemmas, no polynomial translation of RAT proofs into resolution can exist in general. DRAT and Extended Resolution polynomially simulate each other (Kiesl, Rebola-Pardo and Heule, IJCAR 2018 ○). Extended Resolution has polynomial-size refutations of the pigeonhole formulas (Cook 1976 ○, cited in C2), while resolution needs size 2^{Ω(n)} on them (Haken 1985, C2 ✔). So RAT proofs of PHP can be exponentially shorter than any resolution refutation. **Label: established, via the cited results** (the simulation result is ○, i.e. not re-verified).

The converter and the reference checker therefore reject negative hints with an explicit "RAT hints are not supported" message. Which solvers and options emit RUP-only LRAT is an empirical question for the experiment protocol (`phase-9c-lrat-protocol.md`), not something this note assumes.

## 6. Size

For a lemma with hint chain length j, the converter emits at most j − 1 resolution lines, plus at most one input line per input clause over the whole proof. Before pruning, the certificate therefore has at most m + Σ(j − 1) lines. Running time is O(Σ over hints of the hint clause's size), plus the set operations of the resolutions, whose widths are bounded by the number of variables.

# Literature note — resolution, proof complexity, and barriers

This note is Phase 6 deliverable 7. It separates four questions that are easy to conflate:

1. **Soundness:** does an accepted refutation imply UNSAT?
2. **Completeness:** does every UNSAT formula *have* a refutation?
3. **Proof size:** how *long* must refutations be?
4. **Search:** can refutations or models be *found* efficiently?

Phase 6 answers (1) for its own checker and relies on the literature for (2). It says nothing new about (3) or (4).

**Verification status.** Entries marked ✔ had their bibliographic metadata (authors, title, venue, volume, pages, year) and summarised main result checked against publisher or indexing records during the 2026-12-04 audit. Entries marked ○ are standard references whose metadata were *not* re-checked in that session; check them before quoting a precise statement.

Each entry gives: **Statement** (informal but faithful), **Assumptions**, **Establishes**, **Does not establish**, **Relevance**.

---

## A. Foundations

### A1. Cook–Levin: SAT is NP-complete ✔ (Cook) / ○ (Levin)
- S. A. Cook, "The complexity of theorem-proving procedures", STOC 1971, 151–158, doi:10.1145/800157.805047. L. A. Levin, "Universal sequential search problems", *Problems of Information Transmission* 9(3), 1973 ○.
- **Statement:** SAT ∈ NP, and every language in NP reduces to SAT in polynomial time.
- **Establishes:** a polynomial-time SAT algorithm would give P = NP.
- **Does not establish:** any lower bound. Slow benchmark behaviour of particular solvers is not evidence that P ≠ NP.
- **Relevance:** this is why the project studies SAT at all.

### A2. Cook–Reckhow: proof systems and NP vs coNP ✔
- S. A. Cook and R. A. Reckhow, "The relative efficiency of propositional proof systems", *J. Symbolic Logic* 44(1):36–50, 1979, doi:10.2307/2273702.
- **Statement:** defines a propositional proof system as a polynomial-time-checkable surjection onto the tautologies (equivalently, the unsatisfiable CNFs, via refutations). A *polynomially bounded* proof system exists **iff NP = coNP**.
- **Establishes:** proving super-polynomial lower bounds for ever-stronger proof systems is a programme towards NP ≠ coNP, which would imply P ≠ NP.
- **Does not establish:** a lower bound for any particular system. A lower bound for one system (for example resolution) says nothing about stronger systems (Frege, Extended Frege).
- **Relevance:** the Phase 6 checker is exactly the "polynomial-time verifier" in this definition, specialised to resolution. Its existence is required by the definition and has no bearing on whether short proofs exist.

## B. Resolution: soundness and completeness

### B1. Robinson: the resolution principle ✔
- J. A. Robinson, "A machine-oriented logic based on the resolution principle", *J. ACM* 12(1):23–41, 1965, doi:10.1145/321250.321253.
- **Statement:** resolution is sound and refutation-complete (shown there for first-order clausal logic; the propositional case is a special case).
- **Establishes:** every unsatisfiable finite propositional CNF has a resolution refutation.
- **Does not establish:** any bound on the refutation's length.
- **Relevance:** completeness of the proof system that the Phase 6 grammar encodes. Our grammar allows inputs in any order, arbitrary earlier parents and tautological clauses, so every textbook refutation can be serialised in it.

### B2. Davis–Putnam and DPLL ○
- M. Davis and H. Putnam, "A computing procedure for quantification theory", *J. ACM* 7(3):201–215, 1960. M. Davis, G. Logemann and D. Loveland, "A machine program for theorem-proving", *Comm. ACM* 5(7):394–397, 1962.
- **Statement:** unit propagation, pure-literal elimination and splitting preserve satisfiability; DPLL is a complete decision procedure.
- **Relevance:** the theoretical basis of the Phase 2/3 solvers.

### B3. DPLL search trees ≈ tree-like resolution ✔ (as discussed in)
- P. Beame, H. Kautz and A. Sabharwal, "Towards understanding and harnessing the potential of clause learning", *JAIR* 22:319–351, 2004.
- **Statement (folklore, formalised in this literature):** the search tree of an UNSAT run of DPLL without clause learning can be converted into a tree-like resolution refutation whose size is linear in the size of the search tree. Hence tree-like resolution lower bounds are lower bounds on DPLL running time, whatever the branching heuristic.
- **Relevance:** the theorem that Phase 7 implements constructively (the project-specific construction and its proof are in Phase 7's `PHASE.md`). It turns a solver UNSAT claim into a certificate the Phase 6 checker can verify.

### B4. CDCL p-simulates resolution ✔
- K. Pipatsrisawat and A. Darwiche, "On the power of clause-learning SAT solvers as resolution engines", *Artificial Intelligence* 175(2):512–525, 2011, doi:10.1016/j.artint.2010.10.002.
- **Statement:** CDCL with restarts and idealised (non-deterministic) branching polynomially simulates general resolution.
- **Does not establish:** that practical CDCL heuristics find short proofs.
- **Relevance:** explains why moving from DPLL to CDCL changes which proof-size lower bounds apply.

## C. Resolution proof size — known lower bounds

### C1. Tseitin: regular resolution lower bounds ○
- G. S. Tseitin, "On the complexity of derivation in propositional calculus", in *Structures in Constructive Mathematics and Mathematical Logic, Part II*, 1968 (English translation 1970).
- **Statement:** exponential lower bounds for *regular* resolution on graph-parity ("Tseitin") formulas. The same paper introduced the extension rule (Extended Resolution).

### C2. Haken: the pigeonhole principle needs exponential resolution ✔
- A. Haken, "The intractability of resolution", *Theoret. Comput. Sci.* 39(2–3):297–308, 1985, doi:10.1016/0304-3975(85)90144-6.
- **Statement:** every resolution refutation of PHP^{n+1}_n has size 2^{Ω(n)}.
- **Assumptions:** the standard CNF encoding (pigeon clauses plus hole clauses), which is the encoding of `pigeonhole_cnf` with holes = pigeons − 1, excluding its extra "functional" clauses. ⚠ The project's encoding *adds* the at-most-one-hole-per-pigeon clauses. Adding clauses can only make refutation easier, so Haken's bound does not transfer automatically. The functional PHP variant is also known to be exponentially hard for resolution, but that citation has not been verified here.
- **Does not establish:** hardness for stronger systems. Extended Resolution and Extended Frege have polynomial-size PHP proofs (Cook–Reckhow 1979, as noted in Haken's abstract).
- **Relevance:** predicts that the UNSAT pigeonhole runs (Phase 4) and their Phase 7 certificates must grow exponentially. This is an established theorem, not something the experiments demonstrate.

### C3. Urquhart: Tseitin formulas on expanders ✔
- A. Urquhart, "Hard examples for resolution", *J. ACM* 34(1):209–219, 1987, doi:10.1145/7531.8928.
- **Statement:** exponential resolution lower bounds for Tseitin formulas on suitable expander graphs.

### C4. Chvátal–Szemerédi: random k-CNF ✔
- V. Chvátal and E. Szemerédi, "Many hard examples for resolution", *J. ACM* 35(4):759–768, 1988, doi:10.1145/48014.48016.
- **Statement:** for k ≥ 3 and clause density c above a threshold condition stated in the paper, a random k-CNF with cn clauses is UNSAT with high probability, and every resolution refutation has size 2^{Ω(n)} with high probability.
- **Does not establish:** anything at a *fixed* finite n, or for the near-threshold densities (≈ 4.26 for k = 3) unless they satisfy the paper's density condition.
- **Relevance:** the asymptotic counterpart of the Phase 5 random-UNSAT observations. Finite fits neither confirm nor refute it.

### C5. Ben-Sasson–Wigderson: size–width ✔
- E. Ben-Sasson and A. Wigderson, "Short proofs are narrow — resolution made simple", *J. ACM* 48(2):149–169, 2001.
- **Statement:** with n variables and initial width w₀, tree-like refutation size S_T satisfies width ≤ w₀ + log₂ S_T. General refutation size S satisfies width ≤ w₀ + O(√(n log S)). Consequently, large minimum width forces large size.
- **Relevance:** proof *width* is a cheap, measurable statistic that Phase 7 certificates can report. Width lower bounds are how C2–C4 are proved uniformly.

### C6. Tree-like vs general resolution ○
- E. Ben-Sasson, R. Impagliazzo and A. Wigderson, "Near optimal separation of tree-like and general resolution", *Combinatorica* 24(4):585–603, 2004 ○.
- **Statement (as commonly cited):** there are formula families with general resolution refutations of size S whose tree-like refutations need size exp(Ω(S / log S)). Tree-like resolution is therefore (almost maximally) exponentially weaker than general resolution in the worst case.
- **Relevance:** Phase 9b compares tree-like (DPLL) and DAG-like (CDCL) certificates. The theorem is a worst-case separation and does not predict the gap on random 3-CNF, where both systems need exponential size (C4).

## D. Fine-grained and algorithmic results

### D1. Exponential Time Hypothesis ✔
- R. Impagliazzo and R. Paturi, "On the complexity of k-SAT", *J. Comput. Syst. Sci.* 62(2):367–375, 2001, doi:10.1006/jcss.2000.1727.
- **Statement:** defines s_k = inf{δ : k-SAT in time 2^{δn}}. ETH is the *hypothesis* s₃ > 0. Under ETH, s_k increases infinitely often.
- **Status:** ETH is a conjecture, strictly stronger than P ≠ NP.

### D2. Upper bounds ○
- U. Schöning, "A probabilistic algorithm for k-SAT and constraint satisfaction problems", FOCS 1999: randomised (2 − 2/k)^n · poly(n) for k-SAT. R. Paturi, P. Pudlák, M. Saks and F. Zane (PPSZ), *J. ACM* 52(3):337–364, 2005: improved bounds.
- **Relevance:** exponential *upper* bounds; they show 2^n is not the right base for 3-SAT and are a natural baseline for Phase 9.

## E. Circuit complexity ○

- Shannon (1949): almost all Boolean functions need circuits of size Ω(2^n/n) (counting argument; non-constructive).
- Furst–Saxe–Sipser (1984) and Håstad (1986): parity ∉ AC⁰, with exponential size lower bounds for constant depth.
- Razborov (1985): super-polynomial *monotone* circuit lower bounds for CLIQUE.
- R. Williams, "Nonuniform ACC circuit lower bounds", *J. ACM* 61(1), 2014: NEXP ⊄ ACC⁰, obtained via faster-than-brute-force SAT algorithms for ACC circuits. It is a concrete link between SAT algorithms and lower bounds.
- **Does not establish:** any super-linear lower bound for explicit functions against general Boolean circuits. NP ⊄ P/poly (which would imply P ≠ NP) remains open.

## F. Barriers — what any P ≠ NP proof must avoid

### F1. Relativization ✔
- T. Baker, J. Gill and R. Solovay, "Relativizations of the P =? NP question", *SIAM J. Comput.* 4(4):431–442, 1975.
- **Statement:** there are oracles A and B with P^A = NP^A and P^B ≠ NP^B. So no proof technique that relativizes (pure simulation or diagonalization) resolves P vs NP.

### F2. Natural proofs ✔
- A. A. Razborov and S. Rudich, "Natural proofs", *J. Comput. Syst. Sci.* 55(1):24–35, 1997.
- **Statement:** if sufficiently strong pseudorandom functions exist, no "natural" property (constructive and large) can prove super-polynomial circuit lower bounds against P/poly.

### F3. Algebrization ✔
- S. Aaronson and A. Wigderson, "Algebrization: a new barrier in complexity theory", *ACM TOCT* 1(1), 2009 (STOC 2008).
- **Statement:** techniques that "algebrize" (including arithmetization as used in IP = PSPACE) cannot resolve P vs NP.

**Relevance of F1–F3 to this project:** none of the project's computational work could ever amount to a proof of P ≠ NP. Experiments are finite, and proof-complexity lower bounds for specific weak systems (resolution) are known *not* to imply NP ≠ coNP by themselves. The barriers constrain proposed proof *strategies*. Any argument developed here must be checked against them (roadmap, adversarial review).

## G. Proof formats used in practice ✔

- N. Wetzler, M. Heule and W. Hunt, "DRAT-trim: efficient checking and trimming using expressive clausal proofs", SAT 2014 ○.
- L. Cruz-Filipe, M. Heule, W. Hunt, M. Kaufmann and P. Schneider-Kamp, "Efficient certified RAT verification", CADE-26, LNCS 10395:220–236, 2017, doi:10.1007/978-3-319-63046-5_14 ✔. Introduces LRAT; certified checkers in Coq and ACL2.
- B. Kiesl, A. Rebola-Pardo and M. J. H. Heule, "Extended resolution simulates DRAT", IJCAR 2018, LNCS 10900 ○. DRAT and Extended Resolution polynomially simulate each other.
- **Relevance:** Phase 9c translates LRAT hint chains into Phase 6 resolution steps, so the project can check proofs from production solvers (conversion note `docs/experiments/phase-9c-lrat-conversion.md`). Together with C2 and Cook's polynomial ER proofs of PHP, the simulation result shows that RAT steps cannot be translated into resolution with polynomial overhead in general. Phase 9c therefore rejects them.

## H. Textbooks ○

- S. Arora and B. Barak, *Computational Complexity: A Modern Approach*, Cambridge University Press, 2009.
- J. Krajíček, *Proof Complexity*, Cambridge University Press, 2019.
- S. Jukna, *Boolean Function Complexity: Advances and Frontiers*, Springer, 2012.

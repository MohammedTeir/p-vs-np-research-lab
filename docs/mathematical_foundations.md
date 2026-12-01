# Mathematical foundations

A Boolean variable is True or False. A literal is a variable or its negation. A clause is an OR
of literals; a CNF formula is an AND of clauses.

SAT asks whether a CNF formula has a satisfying assignment. Given a complete assignment,
checking all clauses takes time linear in the number of literal occurrences. Therefore SAT is in
NP. SAT is NP-complete by the Cook-Levin theorem.

A polynomial-time SAT algorithm would imply P = NP. Slow performance by selected solvers on
selected inputs does not prove P != NP.

/-!
DIMACS parsing shared by the executables `pnpcheck` (`Main.lean`) and `pnpsolve`
(`SolveMain.lean`). Moved unchanged from `Main.lean`; it is trusted, unverified glue.
-/

def tokens (line : String) : List String :=
  (line.split Char.isWhitespace).filter (fun t => t ≠ "")

/-- DIMACS CNF: lines starting with `c` or `p` are skipped; literals are read until `0`. -/
def parseDimacs (s : String) : Option (List (List Int)) := Id.run do
  let mut clauses : Array (List Int) := #[]
  let mut cur : Array Int := #[]
  for line in s.splitOn "\n" do
    let t := line.trimLeft
    if t.startsWith "c" || t.startsWith "p" then
      continue
    for tok in tokens line do
      match tok.toInt? with
      | none => return none
      | some v =>
        if v == 0 then
          clauses := clauses.push cur.toList
          cur := #[]
        else
          cur := cur.push v
  if cur.isEmpty then
    return some clauses.toList
  else
    return none

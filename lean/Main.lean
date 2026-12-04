import PnP

/-!
`pnpcheck [--reference] FORMULA.cnf PROOF.steps` runs `PnP.checkFast` (proved sound in
`PnP/Fast.lean`), or with `--reference` the list-based `PnP.check` (proved sound in
`PnP/Resolution.lean`). Output `ACCEPT` (exit 0), `REJECT` (exit 1) or a parse or
usage error (exit 2).

Proof format, one step per line (zero-based indices, same order as the JSON
certificates of Phase 6): `i K` for `{"kind":"input","clause":K}` and `r L R X` for
`{"kind":"resolve","left":L,"right":R,"pivot":X}`. Blank lines are ignored.

Trusted, unverified parts: these two parsers and the Python script that converts JSON
certificates into this format (`pnp_lab.lean_bridge`).
-/

open PnP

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

def parseStep (ws : List String) : Option Step :=
  match ws with
  | ["i", k] => k.toNat?.map Step.input
  | ["r", l, r, x] =>
    match l.toNat?, r.toNat?, x.toInt? with
    | some l, some r, some x => some (Step.resolve l r x)
    | _, _, _ => none
  | _ => none

def parseSteps (s : String) : Option (List Step) := Id.run do
  let mut out : Array Step := #[]
  for line in s.splitOn "\n" do
    let ws := tokens line
    if ws.isEmpty then
      continue
    match parseStep ws with
    | none => return none
    | some st => out := out.push st
  return some out.toList

def runChecker (useReference : Bool) (cnf prf : String) : IO UInt32 := do
  let fs ← IO.FS.readFile cnf
  let ps ← IO.FS.readFile prf
  match parseDimacs fs, parseSteps ps with
  | some f, some p =>
    let ok := if useReference then check f p else checkFast f p
    if ok then
      IO.println "ACCEPT"
      return 0
    else
      IO.println "REJECT"
      return 1
  | _, _ =>
    IO.eprintln "parse error"
    return 2

def main (args : List String) : IO UInt32 := do
  match args with
  | [cnf, prf] => runChecker false cnf prf
  | ["--reference", cnf, prf] => runChecker true cnf prf
  | _ =>
    IO.eprintln "usage: pnpcheck [--reference] FORMULA.cnf PROOF.steps"
    return 2

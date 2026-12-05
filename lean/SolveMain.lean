import PnP

/-!
`pnpsolve FORMULA.cnf PROOF.steps` runs `PnP.solve`, the DPLL search whose certificate
construction is proved correct in `PnP/Construction.lean`.

* UNSAT: writes the flattened proof tree in the `pnpcheck` line format, re-checks it with
  `checkFast`, prints `s UNSATISFIABLE` and exits 20. `solve_unsat_sound` proves the
  re-check always succeeds; it is kept as a guard against a miscompiled or modified build.
* SAT: prints `s SATISFIABLE` and a `v` line (the assignment `toAssign`, which
  `solve_sat_sound` proves is a model) and exits 10.
* Search depth exhausted: prints `s UNKNOWN` and exits 0.

Parse errors exit 2. The DIMACS parser and this output code are trusted glue.
-/

open PnP

def stepLine : Step → String
  | .input i => s!"i {i}"
  | .resolve l r x => s!"r {l} {r} {x}"

def maxVar (f : List (List Int)) : Nat :=
  f.foldl (fun n c => c.foldl (fun n l => max n l.natAbs) n) 0

def main (args : List String) : IO UInt32 := do
  match args with
  | [cnf, out] =>
    let text ← IO.FS.readFile cnf
    match parseDimacs text with
    | none =>
      IO.eprintln "parse error"
      return 2
    | some f =>
      match solve f with
      | .sat σ =>
        let a := toAssign σ
        let vals := (List.range (maxVar f)).map fun i =>
          if a (i + 1) then s!"{i + 1}" else s!"-{i + 1}"
        IO.println "s SATISFIABLE"
        IO.println ("v " ++ " ".intercalate (vals ++ ["0"]))
        return 10
      | .closed t _ =>
        let p := t.steps 0
        if checkFast f p then
          IO.FS.writeFile out ("\n".intercalate (p.map stepLine) ++ "\n")
          IO.println "s UNSATISFIABLE"
          IO.println s!"c certificate lines {p.length}"
          return 20
        else
          IO.eprintln "internal error: certificate rejected"
          return 3
      | .unknown =>
        IO.println "s UNKNOWN"
        return 0
  | _ =>
    IO.eprintln "usage: pnpsolve FORMULA.cnf PROOF.steps"
    return 2

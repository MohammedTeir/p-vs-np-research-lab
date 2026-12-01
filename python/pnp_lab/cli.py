import argparse
from .dimacs import read_dimacs, write_dimacs
from .generator import random_k_sat, planted_k_sat
from .verifier import verify_assignment, parse_signed_assignment
from .solver import solve

def main():
    parser = argparse.ArgumentParser(prog="pnp-lab")
    sub = parser.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("--vars", type=int, required=True)
    gen.add_argument("--clauses", type=int, required=True)
    gen.add_argument("--k", type=int, default=3)
    gen.add_argument("--seed", type=int, default=0)
    gen.add_argument("--planted", action="store_true")
    gen.add_argument("--out", required=True)
    ins = sub.add_parser("inspect")
    ins.add_argument("file")
    ver = sub.add_parser("verify")
    ver.add_argument("file")
    ver.add_argument("--assignment", required=True)
    sat = sub.add_parser("solve")
    sat.add_argument("file")
    sat.add_argument("--max-decisions", type=int, default=None)
    args = parser.parse_args()

    if args.command == "generate":
        if args.planted:
            clauses, witness = planted_k_sat(args.vars, args.clauses, args.k, args.seed)
        else:
            clauses = random_k_sat(args.vars, args.clauses, args.k, args.seed)
        write_dimacs(clauses, args.vars, args.out)
        print(f"Generated {len(clauses)} clauses: {args.out}")
        if args.planted:
            print("Planted witness:", ",".join(
                str(i + 1 if v else -(i + 1)) for i, v in enumerate(witness)))
    elif args.command == "inspect":
        n, clauses = read_dimacs(args.file)
        print(f"Variables: {n}")
        print(f"Clauses: {len(clauses)}")
        print(f"Clause/variable ratio: {len(clauses)/n if n else 0:.4f}")
        print(f"Maximum clause width: {max(map(len, clauses), default=0)}")
    elif args.command == "verify":
        n, clauses = read_dimacs(args.file)
        assignment = parse_signed_assignment(args.assignment, n)
        print("SAT: assignment satisfies formula" if verify_assignment(clauses, assignment)
              else "NOT SAT: assignment does not satisfy formula")
    elif args.command == "solve":
        n, clauses = read_dimacs(args.file)
        result = solve(clauses, n, max_decisions=args.max_decisions)
        print(f"Status: {result.status}")
        print(f"Decisions: {result.decisions}")
        print(f"Propagations: {result.propagations}")
        if result.assignment is not None:
            signed = [str(i if value else -i)
                      for i, value in enumerate(result.assignment, start=1)]
            print("Assignment:", " ".join(signed))

if __name__ == "__main__":
    main()

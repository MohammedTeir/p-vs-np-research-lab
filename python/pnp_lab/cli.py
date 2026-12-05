import argparse
from .dimacs import read_dimacs, write_dimacs
from .generator import random_k_sat, planted_k_sat
from .verifier import verify_assignment, parse_signed_assignment
from .solver import solve
from .resolution import verify_resolution_refutation
from .certified import CERTIFICATION_FIELDS, certify_experiment_rows, solve_with_certificate
from .benchmark import parse_sizes, run_benchmarks, write_csv
from .experimental import EXPERIMENT_FIELDS, SUMMARY_FIELDS, parse_ratios, run_experiment_matrix, summarize_experiments, write_experiment_csv
from .structured import STRUCTURED_FIELDS, run_pigeonhole_benchmarks, summarize_pigeonhole, write_structured_csv, structured_metadata
from pathlib import Path
import json
import subprocess



def _reject_duplicate_json_keys(pairs):
    """Reject duplicate object keys instead of silently keeping the last value."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result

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
    sat.add_argument("--certificate", default=None,
                     help="on UNSAT, write a resolution refutation (Phase 6 JSON) to this path")
    bench = sub.add_parser("benchmark")
    bench.add_argument("--vars", required=True, help="comma-separated variable counts")
    bench.add_argument("--ratio", type=float, default=4.0)
    bench.add_argument("--k", type=int, default=3)
    bench.add_argument("--seed", type=int, default=42)
    bench.add_argument("--family", choices=("random", "planted", "planted-balanced"), default="planted")
    bench.add_argument("--repeats", type=int, default=1)
    bench.add_argument("--max-decisions", type=int, default=100000)
    bench.add_argument("--out", required=True)
    exp = sub.add_parser("experiment")
    exp.add_argument("--vars", required=True)
    exp.add_argument("--ratios", required=True)
    exp.add_argument("--seeds-per-group", type=int, default=10)
    exp.add_argument("--base-seed", type=int, default=42)
    exp.add_argument("--k", type=int, default=3)
    exp.add_argument("--families", default="planted,random")
    exp.add_argument("--max-decisions", type=int, default=2000)
    exp.add_argument("--out", required=True)
    exp.add_argument("--summary-out", required=True)
    structured = sub.add_parser("pigeonhole-benchmark")
    structured.add_argument("--pigeons", required=True, help="comma-separated positive pigeon counts")
    structured.add_argument("--hole-offsets", default="-1,0", help="comma-separated offsets added to each pigeon count")
    structured.add_argument("--max-decisions", type=int, default=100000)
    structured.add_argument("--out", required=True)
    structured.add_argument("--summary-out", required=True)
    structured.add_argument("--metadata-out", required=True)
    analyze = sub.add_parser("complexity-analyze")
    analyze.add_argument("--input", required=True, help="Phase 4/5 raw experiment CSV")
    analyze.add_argument("--structure-out", required=True)
    analyze.add_argument("--scaling-out", required=True)
    analyze.add_argument("--fits-out", required=True)
    resolution = sub.add_parser("verify-resolution")
    resolution.add_argument("file", help="DIMACS CNF input")
    resolution.add_argument("--proof", required=True, help="JSON resolution certificate")
    lrat_check = sub.add_parser(
        "verify-lrat", help="reference check of a RUP-only LRAT refutation (Phase 9c)")
    lrat_check.add_argument("file", help="DIMACS CNF input")
    lrat_check.add_argument("--lrat", required=True, help="textual LRAT proof")
    lrat_conv = sub.add_parser(
        "lrat-to-resolution",
        help="convert a RUP-only LRAT refutation into a Phase 6 resolution certificate")
    lrat_conv.add_argument("file", help="DIMACS CNF input")
    lrat_conv.add_argument("--lrat", required=True, help="textual LRAT proof")
    lrat_conv.add_argument("--out", required=True, help="output JSON certificate")
    lrat_conv.add_argument("--lean-steps", default=None,
                           help="also write the certificate in the pnpcheck line format")
    scaling = sub.add_parser("scaling-analyze",
                             help="Phase 8 censoring-aware, outcome-unconditional analysis")
    scaling.add_argument("--input", required=True, nargs="+", help="raw experiment CSV(s)")
    scaling.add_argument("--out", required=True, help="JSON report path")
    scaling.add_argument("--resamples", type=int, default=2000)
    scaling.add_argument("--seed", type=int, default=0)
    certify = sub.add_parser("certify-experiments",
                             help="re-run recorded UNSAT rows and verify resolution certificates")
    certify.add_argument("--input", required=True, help="Phase 4/5 raw experiment CSV")
    certify.add_argument("--max-decisions", type=int, required=True,
                         help="decision budget used for the original run")
    certify.add_argument("--out", required=True)
    certify.add_argument("--certificates-dir", default=None)
    args = parser.parse_args()

    if args.command == "generate":
        if args.planted:
            clauses, witness = planted_k_sat(args.vars, args.clauses, args.k, args.seed)
        else:
            clauses = random_k_sat(args.vars, args.clauses, args.k, args.seed)
        write_dimacs(clauses, args.vars, args.out)
        print(f"Generated {len(clauses)} clauses: {args.out}")
        if args.planted:
            print("Planted witness:", ",".join(str(i + 1 if v else -(i + 1)) for i, v in enumerate(witness)))
    elif args.command == "inspect":
        n, clauses = read_dimacs(args.file)
        print(f"Variables: {n}")
        print(f"Clauses: {len(clauses)}")
        print(f"Clause/variable ratio: {len(clauses)/n if n else 0:.4f}")
        print(f"Maximum clause width: {max(map(len, clauses), default=0)}")
    elif args.command == "verify":
        n, clauses = read_dimacs(args.file)
        assignment = parse_signed_assignment(args.assignment, n)
        print("SAT: assignment satisfies formula" if verify_assignment(clauses, assignment, n) else "NOT SAT: assignment does not satisfy formula")
    elif args.command == "benchmark":
        rows = run_benchmarks(parse_sizes(args.vars), ratio=args.ratio, k=args.k, seed=args.seed, family=args.family, repeats=args.repeats, max_decisions=args.max_decisions)
        write_csv(rows, args.out)
        print(f"Benchmark rows: {len(rows)}")
        for row in rows:
            print(f"{row['family']} n={row['variables']} m={row['clauses']} repeat={row['repeat']} status={row['status']} time_ms={row['runtime_ms']} decisions={row['decisions']} propagations={row['propagations']}")
        print(f"CSV: {args.out}")
    elif args.command == "experiment":
        families = tuple(x.strip() for x in args.families.split(",") if x.strip())
        rows = run_experiment_matrix(parse_sizes(args.vars), parse_ratios(args.ratios), seeds_per_group=args.seeds_per_group, base_seed=args.base_seed, k=args.k, families=families, max_decisions=args.max_decisions)
        summaries = summarize_experiments(rows)
        write_experiment_csv(rows, args.out, EXPERIMENT_FIELDS)
        write_experiment_csv(summaries, args.summary_out, SUMMARY_FIELDS)
        print(f"Independent instances: {len(rows)}")
        print(f"Summary groups: {len(summaries)}")
        print(f"Raw CSV: {args.out}")
        print(f"Summary CSV: {args.summary_out}")
    elif args.command == "pigeonhole-benchmark":
        try:
            pigeon_counts = [int(value.strip()) for value in args.pigeons.split(",") if value.strip()]
            hole_offsets = [int(value.strip()) for value in args.hole_offsets.split(",") if value.strip()]
            rows = run_pigeonhole_benchmarks(
                pigeon_counts,
                hole_offsets=tuple(hole_offsets),
                max_decisions=args.max_decisions,
            )
        except ValueError as exc:
            parser.error(str(exc))
        summaries = summarize_pigeonhole(rows)
        write_structured_csv(rows, args.out, STRUCTURED_FIELDS)
        summary_fields = ("family", "pigeons", "holes", "instances", "sat", "unsat", "unknown")
        write_structured_csv(summaries, args.summary_out, summary_fields)
        try:
            source_commit = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            source_commit = None
        metadata = structured_metadata(
            rows, max_decisions=args.max_decisions, source_commit=source_commit,
        )
        metadata_path = Path(args.metadata_out)
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with metadata_path.open("w", encoding="utf-8") as stream:
            json.dump(metadata, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(f"Structured instances: {len(rows)}")
        print(f"Summary groups: {len(summaries)}")
        print(f"Raw CSV: {args.out}")
        print(f"Summary CSV: {args.summary_out}")
        print(f"Metadata JSON: {args.metadata_out}")
    elif args.command == "complexity-analyze":
        import csv
        from .complexity import analyze_experiment_rows

        with open(args.input, encoding="utf-8", newline="") as stream:
            raw_rows = list(csv.DictReader(stream))
        if not raw_rows:
            parser.error("input CSV contains no experiment rows")
        structural, scaling, fits = analyze_experiment_rows(raw_rows)

        def write_rows(rows, path):
            target = Path(path)
            target.parent.mkdir(parents=True, exist_ok=True)
            fields = list(dict.fromkeys(key for row in rows for key in row))
            with target.open("w", encoding="utf-8", newline="") as output:
                writer = csv.DictWriter(output, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)

        write_rows(structural, args.structure_out)
        write_rows(scaling, args.scaling_out)
        write_rows(fits, args.fits_out)
        print(f"Formula structure rows: {len(structural)}")
        print(f"Scaling summary rows: {len(scaling)}")
        print(f"Scaling fit rows: {len(fits)}")
        print(f"Structure CSV: {args.structure_out}")
        print(f"Scaling CSV: {args.scaling_out}")
        print(f"Fits CSV: {args.fits_out}")
    elif args.command == "verify-resolution":
        # Every rejection path reports a diagnostic and exits with status 2;
        # malformed inputs must never surface as an uncaught traceback
        # (audit finding A-01). UnicodeDecodeError is a ValueError subclass.
        try:
            n, clauses = read_dimacs(args.file)
        except (OSError, ValueError) as exc:
            parser.error(f"invalid DIMACS formula: {exc}")
        try:
            with open(args.proof, encoding="utf-8") as stream:
                payload = json.load(stream, object_pairs_hook=_reject_duplicate_json_keys)
            if not isinstance(payload, dict) or set(payload) != {"steps"}:
                raise ValueError("proof JSON must be an object containing only a steps array")
            verify_resolution_refutation(clauses, n, payload["steps"])
        except RecursionError:
            parser.error("invalid resolution certificate: JSON nesting is too deep")
        except (OSError, ValueError) as exc:
            parser.error(f"invalid resolution certificate: {exc}")
        print("UNSAT: valid resolution refutation certificate")
    elif args.command in ("verify-lrat", "lrat-to-resolution"):
        from .lrat import check_lrat, lrat_to_resolution, parse_lrat
        try:
            n, clauses = read_dimacs(args.file)
        except (OSError, ValueError) as exc:
            parser.error(f"invalid DIMACS formula: {exc}")
        try:
            with open(args.lrat, encoding="utf-8") as stream:
                steps = parse_lrat(stream.read())
            if args.command == "verify-lrat":
                check_lrat(clauses, n, steps)
                print("UNSAT: valid RUP-only LRAT refutation (reference checker)")
                return
            certificate, stats = lrat_to_resolution(clauses, n, steps)
        except (OSError, ValueError) as exc:
            parser.error(f"invalid LRAT proof: {exc}")
        # The converter is untrusted: re-check its output before writing it.
        verify_resolution_refutation(clauses, n, certificate)
        Path(args.out).write_text(json.dumps({"steps": certificate}, separators=(",", ":")) + "\n")
        if args.lean_steps:
            from .lean_bridge import steps_text
            Path(args.lean_steps).write_text(steps_text(certificate))
        print(f"UNSAT: converted {stats.lemmas_converted} lemmas into "
              f"{stats.lines} resolution-certificate lines "
              f"({stats.resolution_steps} resolution steps before pruning, "
              f"{stats.strengthened_lemmas} strengthened lemmas, "
              f"{stats.tautologies_skipped} tautologies skipped); "
              "certificate re-checked by the Phase 6 checker")
        print("Check independently with: pnp-lab verify-resolution "
              f"{args.file} --proof {args.out}")
    elif args.command == "solve":
        n, clauses = read_dimacs(args.file)
        if args.certificate is None:
            result = solve(clauses, n, max_decisions=args.max_decisions)
        else:
            result = solve_with_certificate(clauses, n, max_decisions=args.max_decisions)
        print(f"Status: {result.status}")
        print(f"Decisions: {result.decisions}")
        print(f"Propagations: {result.propagations}")
        if result.assignment is not None:
            signed = [str(i if value else -i) for i, value in enumerate(result.assignment, start=1)]
            print("Assignment:", " ".join(signed))
        if args.certificate is not None and result.status == "UNSAT":
            target = Path(args.certificate)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps({"steps": result.proof}) + "\n", encoding="ascii")
            print(f"Certificate: {args.certificate} ({result.proof_stats['lines']} lines)")
            print("Check independently with: pnp-lab verify-resolution "
                  f"{args.file} --proof {args.certificate}")
    elif args.command == "scaling-analyze":
        import csv
        from .censored import analyze_scaling
        rows = []
        for path in args.input:
            with open(path, encoding="utf-8", newline="") as stream:
                rows.extend(csv.DictReader(stream))
        if not rows:
            parser.error("input CSVs contain no rows")
        report = analyze_scaling(rows, resamples=args.resamples, seed=args.seed)
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Cells: {len(report['cells'])}  Fits: {len(report['fits'])}  "
              f"Comparisons: {len(report['balanced_vs_naive'])}")
        print(f"Report: {args.out}")
    elif args.command == "certify-experiments":
        import csv
        with open(args.input, encoding="utf-8", newline="") as stream:
            raw_rows = list(csv.DictReader(stream))
        rows = certify_experiment_rows(raw_rows, args.max_decisions, args.certificates_dir)
        target = Path(args.out)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=CERTIFICATION_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        verified = sum(1 for r in rows if r["certificate_verified"])
        matches = sum(1 for r in rows if r["search_matches"])
        print(f"Recorded UNSAT rows: {len(rows)}")
        print(f"Certificates verified: {verified}")
        print(f"Re-runs matching recorded search counters: {matches}")
        print(f"CSV: {args.out}")
        if verified != len(rows):
            raise SystemExit(1)


if __name__ == "__main__":
    main()

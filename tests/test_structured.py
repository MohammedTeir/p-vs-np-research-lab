import csv
import json
import pytest

from pnp_lab.structured import (
    STRUCTURED_FIELDS,
    run_pigeonhole_benchmarks,
    summarize_pigeonhole,
    write_structured_csv,
)


def test_pigeonhole_runner_includes_sat_control_and_unsat_family():
    rows = run_pigeonhole_benchmarks([2, 3, 4], hole_offsets=(-1, 0))
    assert len(rows) == 6
    assert all(row["family"] == "pigeonhole" for row in rows)
    for row in rows:
        if row["pigeons"] <= row["holes"]:
            assert row["status"] == "SAT"
            assert row["model_verified"] is True
        else:
            assert row["status"] == "UNSAT"
            assert row["model_verified"] == ""


def test_pigeonhole_runner_is_reproducible_except_runtime():
    first = run_pigeonhole_benchmarks([3, 4], (-1, 0), max_decisions=1000)
    second = run_pigeonhole_benchmarks([3, 4], (-1, 0), max_decisions=1000)
    stable = lambda rows: [
        (r["pigeons"], r["holes"], r["variables"], r["clauses"],
         r["formula_sha256"], r["status"], r["decisions"],
         r["propagations"], r["model_verified"])
        for r in rows
    ]
    assert stable(first) == stable(second)


def test_pigeonhole_summary_keeps_dimensions_separate():
    rows = run_pigeonhole_benchmarks([2, 3], (-1, 0))
    summary = summarize_pigeonhole(rows)
    assert len(summary) == 4
    assert all(item["instances"] == 1 for item in summary)
    assert sum(item["sat"] for item in summary) == 2
    assert sum(item["unsat"] for item in summary) == 2


def test_pigeonhole_csv_schema(tmp_path):
    rows = run_pigeonhole_benchmarks([2], (-1, 0))
    path = tmp_path / "structured.csv"
    write_structured_csv(rows, path, STRUCTURED_FIELDS)
    with path.open(newline="", encoding="utf-8") as stream:
        assert tuple(csv.DictReader(stream).fieldnames) == STRUCTURED_FIELDS


@pytest.mark.parametrize("args", [
    ([], (-1, 0), 100),
    ([2], (), 100),
    ([1], (-1,), 100),
    ([2], (-1, 0), -1),
])
def test_pigeonhole_runner_rejects_invalid_dimensions_and_budget(args):
    with pytest.raises(ValueError):
        run_pigeonhole_benchmarks(*args)


def test_pigeonhole_cli_writes_raw_summary_and_metadata(tmp_path, monkeypatch):
    from pnp_lab.cli import main

    raw = tmp_path / "raw.csv"
    summary = tmp_path / "summary.csv"
    metadata = tmp_path / "metadata.json"
    monkeypatch.setattr("sys.argv", [
        "pnp-lab", "pigeonhole-benchmark",
        "--pigeons", "2",
        "--hole-offsets", "-1,0",
        "--max-decisions", "1000",
        "--out", str(raw),
        "--summary-out", str(summary),
        "--metadata-out", str(metadata),
    ])

    main()

    with raw.open(newline="", encoding="utf-8") as stream:
        raw_rows = list(csv.DictReader(stream))
    with summary.open(newline="", encoding="utf-8") as stream:
        summary_rows = list(csv.DictReader(stream))
    metadata_doc = json.loads(metadata.read_text(encoding="utf-8"))

    assert [row["status"] for row in raw_rows] == ["UNSAT", "SAT"]
    assert len(summary_rows) == 2
    assert metadata_doc["family"] == "pigeonhole"
    assert metadata_doc["max_decisions"] == 1000
    assert metadata_doc["source_commit"] is None or isinstance(metadata_doc["source_commit"], str)

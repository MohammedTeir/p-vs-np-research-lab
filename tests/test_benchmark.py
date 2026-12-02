import csv

import pytest

from pnp_lab.benchmark import CSV_FIELDS, parse_sizes, run_benchmarks, write_csv


def test_parse_sizes():
    assert parse_sizes("10, 20,30") == [10, 20, 30]
    with pytest.raises(ValueError):
        parse_sizes("10,0")


def test_planted_benchmark_is_reproducible_except_runtime():
    first = run_benchmarks([8, 10], ratio=2, k=3, seed=17, repeats=2)
    second = run_benchmarks([8, 10], ratio=2, k=3, seed=17, repeats=2)
    assert len(first) == 4
    assert all(len(row["formula_sha256"]) == 64 for row in first)
    assert all(row["formula_sha256"] == row2["formula_sha256"] for row, row2 in zip(first, second))
    for left, right in zip(first, second):
        assert {k: v for k, v in left.items() if k != "runtime_ms"} == {
            k: v for k, v in right.items() if k != "runtime_ms"
        }
        assert left["status"] == "SAT"
        assert left["model_verified"] is True


def test_random_benchmark_records_valid_status():
    rows = run_benchmarks([6], ratio=2, k=3, seed=9, family="random")
    assert rows[0]["status"] in {"SAT", "UNSAT", "UNKNOWN"}
    if rows[0]["status"] == "SAT":
        assert rows[0]["model_verified"] is True


def test_benchmark_rejects_invalid_parameters():
    with pytest.raises(ValueError):
        run_benchmarks([3], k=4)
    with pytest.raises(ValueError):
        run_benchmarks([5], max_decisions=-1)


def test_csv_schema_and_rows(tmp_path):
    rows = run_benchmarks([5], ratio=2, k=3, repeats=2)
    output = tmp_path / "nested" / "benchmark.csv"
    write_csv(rows, output)
    with output.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        assert tuple(reader.fieldnames) == CSV_FIELDS
        saved = list(reader)
    assert len(saved) == 2
    assert saved[0]["status"] == "SAT"

import csv, pytest
from pnp_lab.experimental import EXPERIMENT_FIELDS,SUMMARY_FIELDS,parse_ratios,run_experiment_matrix,summarize_experiments,write_experiment_csv

def test_parse_ratios():
    assert parse_ratios("3,4.26,5")==[3.0,4.26,5.0]
    with pytest.raises(ValueError): parse_ratios("3,nan")

def test_independent_seeds_and_rows():
    rows=run_experiment_matrix([8],[2.0,3.0],3,100,families=("planted","random"),max_decisions=100)
    assert len(rows)==12 and len({r["seed"] for r in rows})==12
    assert all(r["status"] in ("SAT","UNSAT","UNKNOWN") for r in rows)
    assert all(r["model_verified"] is True for r in rows if r["status"]=="SAT")

def test_summary_counts_unknown_and_quantiles():
    rows=[{"family":"random","variables":10,"ratio":"4.2600","status":s,"runtime_ms":t,"decisions":d,"propagations":p} for s,t,d,p in [("SAT","1",2,4),("UNKNOWN","3",8,12),("UNSAT","2",4,8)]]
    item=summarize_experiments(rows)[0]
    assert (item["sat"],item["unsat"],item["unknown"])==(1,1,1)
    assert item["median_runtime_ms"]=="2.000000" and item["sat_return_rate"]=="0.3333"
    assert float(item["p90_decisions"])>4

def test_csv_outputs(tmp_path):
    rows=run_experiment_matrix([5],[2.0],2,families=("planted",))
    summary=summarize_experiments(rows)
    for data,path,fields in [(rows,tmp_path/"raw.csv",EXPERIMENT_FIELDS),(summary,tmp_path/"summary.csv",SUMMARY_FIELDS)]:
        write_experiment_csv(data,path,fields)
        with path.open(newline="",encoding="utf-8") as stream: assert tuple(csv.DictReader(stream).fieldnames)==fields

def test_invalid_parameters():
    with pytest.raises(ValueError): run_experiment_matrix([3],[2.0],k=4)
    with pytest.raises(ValueError): run_experiment_matrix([3],[2.0],seeds_per_group=0)


def test_seed_schedule_and_solver_outcomes_are_reproducible():
    kwargs = dict(
        sizes=[8, 10],
        ratios=[2.0, 3.0],
        seeds_per_group=2,
        base_seed=20261202,
        families=("random", "planted"),
        max_decisions=100,
    )
    first = run_experiment_matrix(**kwargs)
    second = run_experiment_matrix(**kwargs)

    def stable_fields(rows):
        return [
            (
                row["family"], row["variables"], row["ratio"], row["instance_index"],
                row["seed"], row["formula_sha256"], row["status"], row["decisions"],
                row["propagations"], row["model_verified"],
            )
            for row in rows
        ]

    assert stable_fields(first) == stable_fields(second)
    assert len({row["seed"] for row in first}) == len(first)

import csv, hashlib, math, random
from collections import defaultdict
from pathlib import Path
from statistics import median
from .benchmark import run_benchmarks
from .generator import FAMILIES

EXPERIMENT_FIELDS=("family","variables","clauses","ratio","k","instance_index","seed","formula_sha256","status","runtime_ms","decisions","propagations","model_verified")
SUMMARY_FIELDS=("family","variables","ratio","instances","sat","unsat","unknown","sat_return_rate","median_runtime_ms","runtime_median_ci95_low_ms","runtime_median_ci95_high_ms","p90_runtime_ms","median_decisions","decisions_median_ci95_low","decisions_median_ci95_high","p90_decisions","median_propagations","propagations_median_ci95_low","propagations_median_ci95_high","p90_propagations")
BOOTSTRAP_RESAMPLES = 2000
BOOTSTRAP_CONFIDENCE = 0.95

def parse_ratios(value):
    try: values=[float(x.strip()) for x in value.split(",")]
    except (AttributeError,ValueError) as exc: raise ValueError("ratios must be positive numbers") from exc
    if not values or any(not math.isfinite(x) or x<=0 for x in values): raise ValueError("ratios must be finite positive numbers")
    return values

def percentile(values,p):
    a=sorted(values)
    if not a: raise ValueError("empty percentile input")
    pos=(len(a)-1)*p/100; lo=math.floor(pos); hi=math.ceil(pos)
    return a[lo] if lo==hi else a[lo]*(hi-pos)+a[hi]*(pos-lo)

def bootstrap_median_ci(values, *, seed, resamples=BOOTSTRAP_RESAMPLES, confidence=BOOTSTRAP_CONFIDENCE):
    """Percentile bootstrap CI for the median; resample independent formula observations."""
    sample=[float(value) for value in values]
    if not sample: raise ValueError("bootstrap requires at least one observation")
    if isinstance(resamples,bool) or not isinstance(resamples,int) or resamples<1:
        raise ValueError("resamples must be a positive integer")
    if not 0 < confidence < 1: raise ValueError("confidence must be between zero and one")
    rng=random.Random(seed)
    n=len(sample)
    medians=[median([sample[rng.randrange(n)] for _ in range(n)]) for _ in range(resamples)]
    alpha=(1-confidence)*100
    return percentile(medians,alpha/2), percentile(medians,100-alpha/2)

def _stable_bootstrap_seed(family, variables, ratio, metric):
    payload=f"{family}|{variables}|{ratio}|{metric}|phase4-bootstrap-v1".encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8],"big")

def run_experiment_matrix(sizes,ratios,seeds_per_group=10,base_seed=42,k=3,families=("planted","random"),max_decisions=2000):
    if not sizes or any(isinstance(n,bool) or not isinstance(n,int) or n<1 for n in sizes): raise ValueError("sizes must be positive integers")
    if not ratios or any(not math.isfinite(r) or r<=0 for r in ratios): raise ValueError("ratios must be finite positive numbers")
    if isinstance(seeds_per_group,bool) or not isinstance(seeds_per_group,int) or seeds_per_group<1: raise ValueError("seeds_per_group must be positive")
    if isinstance(base_seed,bool) or not isinstance(base_seed,int): raise ValueError("base_seed must be integer")
    if isinstance(k,bool) or not isinstance(k,int) or k<1 or any(k>n for n in sizes): raise ValueError("k must be positive and no greater than each size")
    if not families or any(f not in FAMILIES for f in families): raise ValueError("invalid families")
    if isinstance(max_decisions,bool) or not isinstance(max_decisions,int) or max_decisions<0: raise ValueError("max_decisions must be non-negative")
    rows=[]
    for fi,family in enumerate(families):
      for si,n in enumerate(sizes):
       for ri,ratio in enumerate(ratios):
        for ii in range(1,seeds_per_group+1):
         seed=base_seed+fi*10_000_019+si*1_000_003+ri*100_003+ii
         result=run_benchmarks([n],ratio=ratio,k=k,seed=seed,family=family,repeats=1,max_decisions=max_decisions)[0]
         rows.append({"family":family,"variables":n,"clauses":round(n*ratio),"ratio":f"{ratio:.4f}","k":k,"instance_index":ii,"seed":seed,"formula_sha256":result["formula_sha256"],"status":result["status"],"runtime_ms":result["runtime_ms"],"decisions":result["decisions"],"propagations":result["propagations"],"model_verified":result["model_verified"]})
    return rows

def summarize_experiments(rows, *, bootstrap_resamples=BOOTSTRAP_RESAMPLES):
    groups=defaultdict(list)
    for row in rows: groups[(row["family"],row["variables"],row["ratio"])].append(row)
    out=[]
    for (family,n,ratio),group in sorted(groups.items()):
        metrics={
            "runtime": [float(x["runtime_ms"]) for x in group],
            "decisions": [float(x["decisions"]) for x in group],
            "propagations": [float(x["propagations"]) for x in group],
        }
        sat=sum(x["status"]=="SAT" for x in group); unsat=sum(x["status"]=="UNSAT" for x in group); unknown=sum(x["status"]=="UNKNOWN" for x in group)
        row={"family":family,"variables":n,"ratio":ratio,"instances":len(group),"sat":sat,"unsat":unsat,"unknown":unknown,"sat_return_rate":f"{sat/len(group):.4f}"}
        for metric,values in metrics.items():
            low,high=bootstrap_median_ci(values,seed=_stable_bootstrap_seed(family,n,ratio,metric),resamples=bootstrap_resamples)
            prefix={"runtime":"runtime","decisions":"decisions","propagations":"propagations"}[metric]
            suffix="_ms" if metric=="runtime" else ""
            row[f"median_{metric}{suffix}"]=f"{median(values):.6f}" if metric=="runtime" else f"{median(values):.2f}"
            row[f"{prefix}_median_ci95_low{suffix}"]=f"{low:.6f}" if metric=="runtime" else f"{low:.2f}"
            row[f"{prefix}_median_ci95_high{suffix}"]=f"{high:.6f}" if metric=="runtime" else f"{high:.2f}"
            row[f"p90_{metric}{suffix}"]=f"{percentile(values,90):.6f}" if metric=="runtime" else f"{percentile(values,90):.2f}"
        out.append(row)
    return out

def write_experiment_csv(rows,path,fields):
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows(rows)

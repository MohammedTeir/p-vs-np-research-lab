import csv, math
from collections import defaultdict
from pathlib import Path
from statistics import median
from .benchmark import run_benchmarks

EXPERIMENT_FIELDS=("family","variables","clauses","ratio","k","instance_index","seed","formula_sha256","status","runtime_ms","decisions","propagations","model_verified")
SUMMARY_FIELDS=("family","variables","ratio","instances","sat","unsat","unknown","sat_return_rate","median_runtime_ms","p90_runtime_ms","median_decisions","p90_decisions","median_propagations","p90_propagations")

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

def run_experiment_matrix(sizes,ratios,seeds_per_group=10,base_seed=42,k=3,families=("planted","random"),max_decisions=2000):
    if not sizes or any(isinstance(n,bool) or not isinstance(n,int) or n<1 for n in sizes): raise ValueError("sizes must be positive integers")
    if not ratios or any(not math.isfinite(r) or r<=0 for r in ratios): raise ValueError("ratios must be finite positive numbers")
    if isinstance(seeds_per_group,bool) or not isinstance(seeds_per_group,int) or seeds_per_group<1: raise ValueError("seeds_per_group must be positive")
    if isinstance(base_seed,bool) or not isinstance(base_seed,int): raise ValueError("base_seed must be integer")
    if isinstance(k,bool) or not isinstance(k,int) or k<1 or any(k>n for n in sizes): raise ValueError("k must be positive and no greater than each size")
    if not families or any(f not in ("planted","random") for f in families): raise ValueError("invalid families")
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

def summarize_experiments(rows):
    groups=defaultdict(list)
    for row in rows: groups[(row["family"],row["variables"],row["ratio"])].append(row)
    out=[]
    for (family,n,ratio),group in sorted(groups.items()):
        times=[float(x["runtime_ms"]) for x in group]; decisions=[float(x["decisions"]) for x in group]; props=[float(x["propagations"]) for x in group]
        sat=sum(x["status"]=="SAT" for x in group); unsat=sum(x["status"]=="UNSAT" for x in group); unknown=sum(x["status"]=="UNKNOWN" for x in group)
        out.append({"family":family,"variables":n,"ratio":ratio,"instances":len(group),"sat":sat,"unsat":unsat,"unknown":unknown,"sat_return_rate":f"{sat/len(group):.4f}","median_runtime_ms":f"{median(times):.6f}","p90_runtime_ms":f"{percentile(times,90):.6f}","median_decisions":f"{median(decisions):.2f}","p90_decisions":f"{percentile(decisions,90):.2f}","median_propagations":f"{median(props):.2f}","p90_propagations":f"{percentile(props,90):.2f}"})
    return out

def write_experiment_csv(rows,path,fields):
    target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields); writer.writeheader(); writer.writerows(rows)

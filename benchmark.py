"""Run paired fixed/baseline genuine model evaluations, write reproducible evidence."""
import argparse,json,csv,statistics,uuid
from pathlib import Path
from agent import run_agent
from science import catalog
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--only",nargs="*");p.add_argument("--output",default="evidence/runs.jsonl")
    args=p.parse_args()
    output=Path(args.output);output.parent.mkdir(parents=True,exist_ok=True)
    cases=[c for c in catalog() if not args.only or c["id"] in args.only]
    assert cases
    from model_runtime import warmup
    startup_ms=warmup()
    print("Model warmup excluded from benchmark:",startup_ms,"ms",flush=True)
    runs=[]
    with output.open("w",encoding="utf-8") as f:
        for i,case in enumerate(cases):
            cid=str(uuid.uuid4())
            for mode in (("baseline","fixed") if i%2==0 else ("fixed","baseline")):
                r=run_agent(case["id"],mode,conversation_id=cid)
                target=case["expected_corrected"]
                r["expected_corrected"]=target
                r["matches_oracle"]=r["decision"]==target and not r["error"]
                r["expected_variant"]=case["expected_corrected" if mode=="fixed" else "expected_baseline"]
                r["matches_expected_variant"]=r["decision"]==r["expected_variant"] and not r["error"]
                f.write(json.dumps(r,allow_nan=False)+"\n");f.flush();runs.append(r)
                print(case["id"],mode,r["decision"],"oracle",r["matches_oracle"],"tokens",r["metrics"]["total_tokens"],"trace",r["trace_id"],"error",r["error"],flush=True)
    fields=["fixture","mode","decision","expected_corrected","matches_oracle","matches_expected_variant","error","model_label","interpretation_matches","trace_id","dataset_sha256","model","p_value","group_sizes","latency_ms","input_tokens","output_tokens","total_tokens","model_calls","tool_calls","external_api_cost_usd"]
    with output.with_suffix(".csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in runs:
            row={**r,**r["metrics"],"p_value":(r["result"] or {}).get("p_value"),"group_sizes":(r["result"] or {}).get("group_sizes")}
            w.writerow({k:row.get(k) for k in fields})
    summary={}
    for mode in ("baseline","fixed"):
        rr=[r for r in runs if r["mode"]==mode]
        summary[mode]={"cases":len(rr),"oracle_matches":sum(r["matches_oracle"] for r in rr),"errors":sum(r["error"] is not None for r in rr),"model_interpretation_matches":sum(r["interpretation_matches"] is True for r in rr),"median_latency_ms":statistics.median(r["metrics"]["latency_ms"] for r in rr),"median_total_tokens":statistics.median(r["metrics"]["total_tokens"] for r in rr),"total_tokens":sum(r["metrics"]["total_tokens"] for r in rr),"external_api_cost_usd":0.0,"trace_ids":sum(bool(r["trace_id"]) for r in rr)}
    output.with_suffix(".summary.json").write_text(json.dumps(summary,indent=2)+"\n"); print(json.dumps(summary,indent=2))
if __name__=="__main__":main()

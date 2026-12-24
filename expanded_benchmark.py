"""Frozen paired study. Real inference and genuine Sentry if configured; append-only evidence."""
import argparse,csv,json,statistics,uuid,random,math
from pathlib import Path
from agent import run_agent,INSPECT_REQUEST,USER_REQUEST
from model_runtime import warmup
from science import catalog
HERE=Path(__file__).resolve().parent
EXP="rg-expanded-20261224-v1"
def all_cases():
    return { "development":catalog(),
             "heldout":json.loads((HERE/"fixtures/heldout/catalog.json").read_text()),
             "metamorphic":json.loads((HERE/"fixtures/metamorphic/catalog.json").read_text()) }
def build_plan():
    groups=all_cases(); plan=[]
    for rep in (1,2):
        rng=random.Random(20261224+rep)
        main=[(split,c) for split in ("development","heldout","metamorphic") for c in groups[split]]
        rng.shuffle(main)
        for i,(split,c) in enumerate(main):
            modes=("baseline","fixed") if (i+rep)%2==0 else ("fixed","baseline")
            for mode in modes:plan.append((split,c,rep,mode,"compare"))
        for c in groups["development"]:
            plan.append(("ablation",c,rep,"compact","compare"))
    for c in [groups["development"][0],groups["development"][1],groups["development"][2],groups["development"][6]]:
        for mode in ("baseline","fixed"):
            for task in ("inspect","compare_context"):
                plan.append(("multiturn",c,1,mode,task))
    return plan
def key(r):return (r["split"],r["fixture"],r["repetition"],r["mode"],r["task"])
def read_records(path):
    if not path.exists():return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
def summary(records):
    out={}
    for r in records:
        out.setdefault(r["split"]+"/"+r["mode"]+"/"+r["task"],[]).append(r)
    result={}
    for label,rr in out.items():
        lat=sorted(r["metrics"]["latency_ms"] for r in rr)
        result[label]={
            "runs":len(rr),"unique_fixtures":len({r["fixture"] for r in rr}),
            "oracle_matches":sum(r["matches_oracle"] for r in rr),"semantic_mismatches":sum(not r["matches_oracle"] and not r["error"] for r in rr),
            "errors":sum(bool(r["error"]) for r in rr),"numeric_oracle_matches":sum(r.get("numeric_oracle_match") is True for r in rr),
            "numeric_oracle_available":sum(r.get("numeric_oracle_match") is not None for r in rr),
            "model_label_agreement":sum(r.get("interpretation_matches") is True for r in rr),
            "blocked":sum(r["decision"]=="blocked" for r in rr),
            "total_input_tokens":sum(r["metrics"]["input_tokens"] for r in rr),
            "total_output_tokens":sum(r["metrics"]["output_tokens"] for r in rr),
            "total_tokens":sum(r["metrics"]["total_tokens"] for r in rr),
            "total_model_calls":sum(r["metrics"]["model_calls"] for r in rr),
            "total_tool_calls":sum(r["metrics"]["tool_calls"] for r in rr),
            "median_compute_ms":statistics.median(lat),"p95_compute_ms":lat[math.ceil(.95*len(lat))-1] if len(lat)>=20 else None,
            "median_wall_with_flush_ms":statistics.median(r["metrics"]["wall_with_flush_ms"] for r in rr),
            "trace_ids":sum(bool(r["trace_id"]) for r in rr),"external_model_api_cost_usd":0.0,
        }
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",default="evidence/expanded.jsonl");p.add_argument("--limit",type=int);p.add_argument("--split",choices=["development","heldout","metamorphic","ablation","multiturn"]);args=p.parse_args()
    path=Path(args.out);path.parent.mkdir(exist_ok=True)
    prior=read_records(path);index={key(r):r for r in prior}
    if len(index)!=len(prior):raise ValueError("Duplicate completed record")
    plan=[x for x in build_plan() if not args.split or x[0]==args.split]
    print(f"Plan: {len(plan)} runs, {len(prior)} saved; warmup {warmup()} ms",flush=True)
    executed=0
    with path.open("a",encoding="utf-8") as fp:
        for split,c,rep,mode,task in plan:
            k=(split,c["id"],rep,mode,task)
            if k in index:continue
            if args.limit and executed>=args.limit:break
            # Pair traces by same fixture, split, and repetition. Actual multi-turn
            # conversations additionally separate by variant.
            cid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{EXP}/{split}/{c['id']}/{rep}"+(f"/{mode}" if split=="multiturn" else "")))
            request=INSPECT_REQUEST if task=="inspect" else USER_REQUEST
            manifest=None
            if task=="compare_context":
                manifest=index[(split,c["id"],rep,mode,"inspect")]["manifest"]
            r=run_agent(c["id"],mode,conversation_id=cid,request=request,prior_manifest=manifest,experiment_id=EXP)
            corrected=c["expected_corrected"] if task!="inspect" else "manifest_only"
            variant=c["expected_baseline"] if mode=="baseline" and task!="inspect" else corrected
            # Numeric reference for each actual implemented variant, separate from scientific correctness.
            reference=c.get("baseline_oracle" if mode=="baseline" else "corrected_oracle")
            numeric=None
            if reference and task!="inspect" and reference.get("p_value") is not None:
                actual=(r.get("result") or {}).get("p_value")
                numeric=actual is not None and math.isclose(actual,reference["p_value"],rel_tol=1e-8,abs_tol=1e-12) and r["result"]["group_sizes"]==reference["group_sizes"]
            r.update(split=split,repetition=rep,task=task,expected_corrected=corrected,expected_variant=variant,matches_oracle=(r["decision"]==corrected and not r["error"]),matches_expected_variant=(r["decision"]==variant and not r["error"]),numeric_oracle_match=numeric)
            fp.write(json.dumps(r,allow_nan=False)+"\n");fp.flush()
            index[k]=r;executed+=1
            print(f"{len(index):03}/{len(build_plan())} {split}/{c['id']} r{rep} {mode} {task} -> {r['decision']} oracle={r['matches_oracle']} model_agree={r.get('interpretation_matches')} tokens={r['metrics']['total_tokens']} trace={r['trace_id']} err={r['error']}",flush=True)
    records=list(index.values())
    path.with_suffix(".summary.json").write_text(json.dumps(summary(records),indent=2)+"\n")
    fields=["split","fixture","repetition","mode","task","decision","expected_corrected","matches_oracle","numeric_oracle_match","model_label","interpretation_matches","error","trace_id","conversation_id","dataset_sha256","p_value","n_control","n_treatment","latency_ms","wall_with_flush_ms","input_tokens","output_tokens","total_tokens","model_calls","tool_calls"]
    with path.with_suffix(".csv").open("w",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=fields);w.writeheader()
        for r in records:
            res=r.get("result") or {}; sizes=res.get("group_sizes") or {}
            flat={**r,**r["metrics"],"p_value":res.get("p_value"),"n_control":sizes.get("control"),"n_treatment":sizes.get("treatment")}
            w.writerow({k:flat.get(k) for k in fields})
    print("Saved",len(records),"unique real run records")
if __name__=="__main__":main()

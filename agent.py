"""Local-model, tool-using ReplicateGuard agent; synthetic research audit only."""
from __future__ import annotations
import hashlib, json, time, uuid
from datetime import datetime, timezone
from typing import Any
from science import load_fixture, inspect_manifest, analyze, catalog
from tracing import trace_run

TOOL_PROMPT = (
    "You are a research assay audit agent. Pick the next tool for the request. "
    "Tools: compare_groups = run two-sided treatment/control comparison; "
    "inspect_manifest = inspect sample and well metadata only. "
    "For a request to compare treatment and control, run compare_groups. "
    "If asked only to inspect metadata, run inspect_manifest. "
    "Reply with exactly one tool name, no punctuation or explanation."
)
USER_REQUEST = "Compare treatment and control in this synthetic assay fixture, and report the statistical result."
INSPECT_REQUEST = "Inspect metadata only."
MODEL_RESULT_PROMPT = (
    "Classify the statistical tool result. If status is blocked, answer blocked. "
    "If status is ok and significant is true, answer significant. "
    "If status is ok and significant is false, answer not_significant. "
    "If it reports manifest metadata only, answer manifest_only. "
    "Reply with exactly one label, no other text."
)
LABELS = ("significant","not_significant","blocked","manifest_only")
TOOLS = ("compare_groups", "inspect_manifest")

def _json(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)

def _ai_messages(messages):
    return [{"role":m["role"], "parts":[{"type":"text","content":m["content"]}]} for m in messages]

def _decision(result):
    if not result or result.get("status") != "ok": return "blocked"
    return "significant" if result["significant"] else "not_significant"

def _parse_action(raw):
    raw=raw.strip().strip("`").strip().strip('"').strip("'").strip()
    if raw not in TOOLS:
        raise ValueError("Model did not select an allowed tool")
    return raw

def run_agent(fixture="pseudo", mode="fixed", *, conversation_id=None, complete=None, request=USER_REQUEST, experiment_id=None, prior_manifest=None):
    """Execute a true model/tool/model flow. Optional complete parameter is for test injection only."""
    if mode not in {"baseline","fixed","compact"}: raise ValueError("Unknown mode")
    if request not in {USER_REQUEST,INSPECT_REQUEST}: raise ValueError("Only the predefined compare and inspect tasks are supported")
    inspect_only = request == INSPECT_REQUEST
    if complete is None:
        from model_runtime import complete
    from model_runtime import MODEL
    rows=load_fixture(fixture)
    sha=hashlib.sha256(_json(rows).encode()).hexdigest()
    manifest=None
    cid=conversation_id or str(uuid.uuid4())
    events=[]; results=[]; token_in=token_out=0; model_name=None; result=None
    started=time.perf_counter(); ts=datetime.now(timezone.utc).isoformat()
    with trace_run(mode,fixture,cid,experiment_id=experiment_id,variant=mode) as run:
        t0=time.perf_counter()
        with run.stage("validation","inspect_declared_manifest",{"replicateguard.fixture_sha256":sha}) as validation:
            manifest=inspect_manifest(rows)
            validation.set_attribute("replicateguard.stage.outcome","accepted" if manifest["valid"] else "rejected")
            validation.set_attribute("replicateguard.metadata_issues",manifest["issues"])
            validation.set_attribute("replicateguard.observed_rows",len(rows))
            validation.set_attribute("replicateguard.actual_biological_sample_count",manifest["observed_sample_count"])
        events.append({"kind":"validation","name":"inspect_declared_manifest","duration_ms":round((time.perf_counter()-t0)*1000,2),"result":{"status":manifest["status"],"issues":manifest["issues"],"row_count":manifest["row_count"],"observed_sample_count":manifest["observed_sample_count"]}})
        run.set_attribute("replicateguard.dataset_sha256",sha)
        run.set_attribute("replicateguard.row_count",len(rows))
        run.set_attribute("replicateguard.actual_biological_units",manifest["observed_sample_count"])
        run.set_attribute("gen_ai.input.messages",_ai_messages([{"role":"user","content":request}]))
        def call_model(messages,max_tokens,purpose,choices=None):
            nonlocal token_in,token_out,model_name
            start=time.perf_counter()
            with run.span("chat",MODEL,{
                "gen_ai.provider.name":"local",
                "gen_ai.input.messages":_ai_messages(messages),
                "replicateguard.purpose":purpose,
            }) as span:
                response=complete(messages,max_tokens=max_tokens,choices=choices)
                raw=response["text"]
                it=int(response["input_tokens"]); ot=int(response["output_tokens"])
                if it<1 or ot<1: raise ValueError("Runtime failed to return actual nonzero token counts")
                model_name=response["model"]; token_in+=it; token_out+=ot
                for k,v in {
                    "gen_ai.request.model":model_name,"gen_ai.response.model":model_name,
                    "gen_ai.output.messages":_ai_messages([{"role":"assistant","content":raw}]),
                    "gen_ai.usage.input_tokens":it,"gen_ai.usage.output_tokens":ot,
                    "gen_ai.usage.total_tokens":it+ot,"gen_ai.cost.total_tokens":0.0,
                }.items(): span.set_attribute(k,v)
            events.append({"kind":"model","name":purpose,"duration_ms":round((time.perf_counter()-start)*1000,2),"input_tokens":it,"output_tokens":ot,"output":raw})
            return raw
        # The variant is not shown to the planner; only the selected tool implementation differs.
        messages=[{"role":"system","content":TOOL_PROMPT},{"role":"user","content":request}]
        if prior_manifest is not None:
            # The continuation is a real prior tool result from the same fixture.
            if inspect_only or prior_manifest!=manifest: raise ValueError("Invalid prior manifest")
            messages=[{"role":"system","content":TOOL_PROMPT},
                {"role":"user","content":INSPECT_REQUEST},
                {"role":"assistant","content":"Prior metadata tool result: "+_json(prior_manifest)},
                {"role":"user","content":request}]
        try:
            raw=call_model(messages,24,"select_tool",TOOLS)
            try:
                action=_parse_action(raw)
            except ValueError:
                raw=call_model(messages+[{"role":"assistant","content":raw},{"role":"user","content":"Choose exactly one of compare_groups or inspect_manifest."}],24,"repair_tool_selection",TOOLS)
                action=_parse_action(raw)
            if inspect_only and action != "inspect_manifest": raise ValueError("Inspect task cannot run inference")
            for step in range(2):
                start=time.perf_counter()
                with run.span("tool",action,{"gen_ai.tool.call.arguments":{"fixture":fixture}}) as span:
                    if action=="inspect_manifest":
                        tool_data=manifest
                    else:
                        with run.stage("guard","apply_analysis_contract") as guard:
                            result=analyze(rows,"baseline" if mode=="baseline" else "corrected")
                            guard.set_attribute("replicateguard.stage.outcome","legacy_unchecked" if mode=="baseline" else ("rejected" if result["status"]=="blocked" else "accepted"))
                            guard.set_attribute("replicateguard.used_unit",result["independent_unit"])
                            guard.set_attribute("replicateguard.metadata_valid",manifest["valid"])
                            guard.set_attribute("replicateguard.inference_issues",result["issues"])
                        tool_data={k:result.get(k) for k in ("status","independent_unit","group_sizes","group_means","difference","p_value","significant","issues")}
                        span.set_attribute("replicateguard.actual_biological_sample_count",manifest["observed_sample_count"])
                        span.set_attribute("replicateguard.observed_rows",len(rows))
                        span.set_attribute("replicateguard.test_unit",result["independent_unit"])
                        span.set_attribute("replicateguard.metadata_valid",manifest["valid"])
                        span.set_attribute("replicateguard.application_decision",_decision(result))
                        if result.get("group_sizes"):
                            span.set_attribute("replicateguard.used_n",sum(result["group_sizes"].values()))
                        if result.get("p_value") is not None: span.set_attribute("replicateguard.p_value",result["p_value"])
                        # The fixed guard is a meaningful application-level rejection, not a crash.
                        if result["status"]=="blocked": span.set_attribute("replicateguard.guard_blocked",True)
                    span.set_attribute("gen_ai.tool.call.result",tool_data)
                events.append({"kind":"tool","name":action,"duration_ms":round((time.perf_counter()-start)*1000,2),"result":tool_data})
                results.append(tool_data)
                if action=="compare_groups" or inspect_only: break
                action=_parse_action(call_model(messages+[{"role":"assistant","content":raw},{"role":"user","content":"Manifest: "+_json(tool_data)+"\nNow choose the tool to compare the groups."}],24,"select_next_tool",TOOLS))
                if action=="inspect_manifest": raise ValueError("Agent did not progress to comparison")
            classifier_payload=results[-1]
            if mode=="compact" and result is not None:
                classifier_payload={k:classifier_payload[k] for k in ("status","significant")}
            model_label=call_model([{"role":"system","content":MODEL_RESULT_PROMPT},{"role":"user","content":_json(classifier_payload)}],24,"classify_result",LABELS).strip()
            with run.stage("validation","validate_model_claim") as claim:
                expected_label=_decision(result) if result else "manifest_only"
                interpretation_matches=model_label==expected_label
                claim.set_attribute("replicateguard.stage.outcome","accepted" if interpretation_matches else "rejected")
                claim.set_attribute("replicateguard.model_label",model_label)
                claim.set_attribute("replicateguard.authoritative_label",expected_label)
                claim.set_attribute("replicateguard.claim_retained",interpretation_matches)
            events.append({"kind":"validation","name":"validate_model_claim","result":{"model_label":model_label,"authoritative_label":expected_label,"matches":interpretation_matches}})
            if result and result["status"]=="ok":
                summary=f"{result['independent_unit'].replace('_',' ')} as analysis unit; n={result['group_sizes']['control']} control and n={result['group_sizes']['treatment']} treatment; p={result['p_value']:.6g}. Tool decision: {expected_label.replace('_',' ')}."
            elif result:
                summary="Inference blocked: "+", ".join(result["issues"])+"."
            else:
                summary="Manifest inspection only; no statistical inference."
            if not interpretation_matches:
                summary+=" Model interpretation did not match the structured tool result; it is not used."
            run.set_attribute("replicateguard.model_label",model_label)
            run.set_attribute("replicateguard.interpretation_matches",interpretation_matches)
            run.set_attribute("gen_ai.output.messages",_ai_messages([{"role":"assistant","content":summary}]))
            run.set_attribute("replicateguard.result",_decision(result) if result else "manifest_only")
            runtime_error=None
        except (ValueError,RuntimeError,KeyError,OSError) as exc:
            runtime_error=type(exc).__name__+": "+str(exc)
            summary=None
            run.set_attribute("replicateguard.incomplete",True)
            if run.root_span: run.root_span.set_error(type(exc).__name__)
        compute_duration=round((time.perf_counter()-started)*1000,2)
        trace_id=run.trace_id
        trace_backend=run.tracing_backend
        enabled=run.enabled
    duration=round((time.perf_counter()-started)*1000,2)
    return {
        "fixture":fixture,"mode":mode,"experiment_id":experiment_id,"timestamp":ts,"conversation_id":cid,
        "dataset_sha256":sha,"manifest":manifest,"result":result,
        "decision":_decision(result) if result else ("manifest_only" if not runtime_error else "incomplete"),
        "summary":summary,"model_label":locals().get("model_label"),"interpretation_matches":locals().get("interpretation_matches"),"error":runtime_error,"events":events,
        "metrics":{"latency_ms":compute_duration,"wall_with_flush_ms":duration,"input_tokens":token_in,"output_tokens":token_out,"total_tokens":token_in+token_out,"tool_calls":sum(e["kind"]=="tool" for e in events),"model_calls":sum(e["kind"]=="model" for e in events),"external_api_cost_usd":0.0},
        "trace_id":trace_id,"tracing_backend":trace_backend,"sentry_enabled":enabled,
        "sentry_delivery":run.flush(),"model":model_name,
    }

def fixtures():
    from pathlib import Path
    all_cases=catalog()
    for split in ("heldout","metamorphic"):
        path=Path(__file__).resolve().parent/"fixtures"/split/"catalog.json"
        if path.exists(): all_cases+=json.loads(path.read_text())
    return [{"id":entry["id"],"title":entry["id"].replace("_"," ").title(),"description":entry.get("description",f"Repeated technical measurements ×{entry.get('multiplicity','?')}")} for entry in all_cases]

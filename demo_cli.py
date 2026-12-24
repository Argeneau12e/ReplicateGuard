"""Small real inference demo; stdout is captured as evidence for the video."""
import json, time, uuid
from agent import run_agent
from model_runtime import warmup
from pathlib import Path

def emit(message):
    print(message,flush=True)

if __name__=="__main__":
    emit("ReplicateGuard | live synthetic assay comparison")
    emit("Model: Qwen2.5-0.5B-Instruct, Q4_K_M, CPU / llama.cpp")
    emit("Starting local model…")
    warm=warmup(); emit(f"Model ready ({warm:.0f} ms warmup).")
    cid=str(uuid.uuid4());outputs=[]
    for mode in ("baseline","fixed"):
        emit(f"RUN {mode.upper()} — fixture pseudo")
        emit("Calling real local model → analytical tool → model classification…")
        r=run_agent("pseudo",mode,conversation_id=cid);outputs.append(r)
        for event in r["events"]:
            if event["kind"]=="model": emit(f"Model {event['name']}: {event['output'].strip()} | {event['input_tokens']} in + {event['output_tokens']} out")
            elif event["kind"]=="tool":
                result=event["result"]
                emit(f"Tool {event['name']}: {result.get('independent_unit', result.get('status'))} | n={result.get('group_sizes', result.get('observed_sample_count', 'n/a'))}")
            else: emit(f"Validation {event['name']}: {json.dumps(event['result'], sort_keys=True)}")
        emit(r["summary"] or "No completed result.")
        emit(f"Trace: {r['trace_id']} | {r['metrics']['total_tokens']} tokens | {r['metrics']['latency_ms']:.0f} ms")
        emit("")
    emit("Same fixture fingerprint: "+str(outputs[0]["dataset_sha256"]==outputs[1]["dataset_sha256"]))
    emit("No inference about real clinical or biological effects is made.")
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/demo-run-next.json").write_text(json.dumps(outputs,indent=2)+"\n")

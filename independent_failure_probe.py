"""Frozen original agent failure injection; no model execution, no Sentry or network."""
from pathlib import Path
import sys,json,os,socket,subprocess,hashlib
from unittest.mock import patch
source=Path(sys.argv[1]);sys.path.insert(0,str(source.resolve()))
import agent
os.environ.pop("SENTRY_DSN",None);os.environ.pop("SENTRY_AUTH_TOKEN",None)
attempts=[]
def deny(*a,**k):attempts.append(1);raise AssertionError("network/subprocess denied")
class Inject:
    def __init__(self,values):self.values=iter(values)
    def __call__(self,*a,**k):
        x=next(self.values)
        if isinstance(x,BaseException):raise x
        return {"text":x,"input_tokens":1,"output_tokens":1,"model":"TEST-only"}
cases=[
("baseline_after_tool","pseudo","baseline",agent.USER_REQUEST,["compare_groups",RuntimeError("test failure")]),
("fixed_after_tool","pseudo","fixed",agent.USER_REQUEST,["compare_groups",RuntimeError("test failure")]),
("compact_after_tool","pseudo","compact",agent.USER_REQUEST,["compare_groups",ValueError("test failure")]),
("fixed_refusal_after_tool","missing_sample","fixed",agent.USER_REQUEST,["compare_groups",OSError("test failure")]),
("fixed_pre_tool","pseudo","fixed",agent.USER_REQUEST,[RuntimeError("test failure")]),
("inspect_after_tool","pseudo","fixed",agent.INSPECT_REQUEST,["inspect_manifest",RuntimeError("test failure")]),
("fixed_normal","pseudo","fixed",agent.USER_REQUEST,["compare_groups","not_significant"]),
("fixed_refusal_normal","missing_sample","fixed",agent.USER_REQUEST,["compare_groups","blocked"]),
("inspect_normal","pseudo","fixed",agent.INSPECT_REQUEST,["inspect_manifest","manifest_only"]),
]
out=[]
with patch.object(socket.socket,"connect",deny),patch.object(socket.socket,"connect_ex",deny),patch.object(socket,"getaddrinfo",deny),patch.object(subprocess,"Popen",deny):
    for name,f,m,req,steps in cases:
        r=agent.run_agent(f,m,complete=Inject(steps),request=req)
        out.append({"case":name,"decision":r["decision"],"error":r["error"],"has_partial_result":r["result"] is not None,"result_status":r["result"]["status"] if r["result"] else None,"summary":r["summary"],"trace_id":r["trace_id"],"model_events":r["metrics"]["model_calls"],"tool_events":r["metrics"]["tool_calls"]})
assert not attempts
print(json.dumps({"source_agent_sha256":hashlib.sha256((source/"agent.py").read_bytes()).hexdigest(),"scope":"injected local planned model replies and errors only; no new inference or telemetry","cases":out,"network_attempts":len(attempts)},indent=2))

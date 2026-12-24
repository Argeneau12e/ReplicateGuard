"""Loopback-only demonstration server. No user uploads, no secret exposure."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, threading
from agent import fixtures,run_agent

STATIC=Path(__file__).resolve().parent/"static"
LOCK=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def json(self,data,status=200):
        body=json.dumps(data,allow_nan=False).encode()
        self.send_response(status); self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path=="/api/fixtures": return self.json(fixtures())
        files={"/":("index.html","text/html"),"/index.html":("index.html","text/html"),"/style.css":("style.css","text/css"),"/app.js":("app.js","text/javascript"),"/static/style.css":("style.css","text/css"),"/static/app.js":("app.js","text/javascript")}
        if self.path not in files: return self.json({"error":"Not found"},404)
        file,ctype=files[self.path]; body=(STATIC/file).read_bytes()
        self.send_response(200);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
    def do_POST(self):
        if self.path!="/api/run": return self.json({"error":"Not found"},404)
        try:
            if self.headers.get("Content-Type","").split(";")[0].strip().lower()!="application/json": return self.json({"error":"JSON content required"},415)
            origin=self.headers.get("Origin")
            if origin and origin not in {"http://127.0.0.1:8765","http://localhost:8765"}: return self.json({"error":"Cross-origin request denied"},403)
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<4096: return self.json({"error":"Invalid payload size"},400)
            req=json.loads(self.rfile.read(size))
            if not isinstance(req,dict) or set(req)-{"fixture","mode"}: return self.json({"error":"Invalid request"},400)
            with LOCK: result=run_agent(req["fixture"],req["mode"])
            self.json(result)
        except (ValueError,KeyError,TypeError) as e: self.json({"error":str(e)},400)
        except Exception as e: self.json({"error":"Agent request failed: "+type(e).__name__},503)
if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()

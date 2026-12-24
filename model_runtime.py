"""Real local inference using an Apache-2.0 Qwen model and llama.cpp.

No model API key or paid API required. A subprocess runs on loopback
in the same process namespace and is reused across inference calls.
"""
from __future__ import annotations

import atexit
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import threading
import time
from urllib.error import URLError, HTTPError
from urllib.request import Request, build_opener, ProxyHandler

MODEL = "Qwen2.5-0.5B-Instruct-Q4_K_M"
DEFAULT_DIR = Path(__file__).resolve().parent.parent / "sentry-preflight"
ARTIFACT_DIR = Path(os.environ.get("REPLICATEGUARD_MODEL_DIR", str(DEFAULT_DIR)))
SERVER = ARTIFACT_DIR / "llama-b13700" / "llama-server"
WEIGHTS = ARTIFACT_DIR / "qwen2.5-0.5b-instruct-q4_k_m.gguf"
_LOCK = threading.RLock()
_PROCESS = None
_ENDPOINT = None
_KEY = None
_OPENER = build_opener(ProxyHandler({}))


def stop_runtime():
    global _PROCESS, _ENDPOINT, _KEY
    with _LOCK:
        if _PROCESS is not None and _PROCESS.poll() is None:
            _PROCESS.terminate()
            try:
                _PROCESS.wait(timeout=4)
            except subprocess.TimeoutExpired:
                _PROCESS.kill()
                _PROCESS.wait(timeout=4)
        _PROCESS = _ENDPOINT = _KEY = None


atexit.register(stop_runtime)


def _request(path, body=None, timeout=60):
    headers = {"Authorization": f"Bearer {_KEY}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = Request(_ENDPOINT + path, data=data, headers=headers)
    try:
        with _OPENER.open(req, timeout=timeout) as r:
            return json.load(r)
    except HTTPError as exc:
        # No secrets or provider responses are added to errors.
        raise RuntimeError(f"Local model returned HTTP {exc.code}") from None


def warmup():
    """Start and verify model process; returns startup latency in milliseconds."""
    global _PROCESS, _ENDPOINT, _KEY
    with _LOCK:
        if _PROCESS is not None and _PROCESS.poll() is None:
            return 0.0
        if not SERVER.is_file() or not WEIGHTS.is_file():
            raise RuntimeError("Local model files not found; run ./setup_model.sh first.")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        _ENDPOINT = f"http://127.0.0.1:{port}"
        _KEY = secrets.token_urlsafe(24)  # ephemeral local-only authentication
        threads = max(1, min(4, int(os.environ.get("REPLICATEGUARD_MODEL_THREADS", "3"))))
        started = time.perf_counter()
        _PROCESS = subprocess.Popen(
            [str(SERVER), "--model", str(WEIGHTS), "--alias", MODEL,
             "--host", "127.0.0.1", "--port", str(port), "-t", str(threads),
             "-c", "4096", "-np", "1", "-ngl", "0", "--jinja"],
            env={**{k:v for k,v in os.environ.items() if k in {"PATH","HOME","LANG","LC_ALL","LD_LIBRARY_PATH","TMPDIR"}}, "LLAMA_API_KEY": _KEY},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if _PROCESS.poll() is not None:
                stop_runtime()
                raise RuntimeError("Local llama.cpp server exited during startup.")
            try:
                if _request("/health", timeout=0.5).get("status") == "ok":
                    return round((time.perf_counter() - started) * 1000, 2)
            except (RuntimeError, URLError, TimeoutError, OSError):
                pass
            time.sleep(0.1)
        stop_runtime()
        raise RuntimeError("Local model not healthy after startup timeout.")


def complete(messages, max_tokens=128, *, choices=None, json_schema=None):
    """Run a real completion with actual token usage returned by llama.cpp.

    Optional choices use a grammar matching exactly one plain-text tool name.
    Optional json_schema instead constrains structured output. No fabricated usage.
    """
    if not 1 <= max_tokens <= 512:
        raise ValueError("max_tokens must be between 1 and 512")
    if choices and json_schema:
        raise ValueError("Use choices or json_schema, not both")
    with _LOCK:
        startup_ms = warmup()
        payload = {"model": MODEL, "messages": messages, "max_tokens": max_tokens,
                   "temperature": 0.0, "seed": 42, "stream": False,
                   "cache_prompt": False}
        if choices:
            if not all(isinstance(x, str) and x for x in choices):
                raise ValueError("choices must contain nonempty strings")
            payload["grammar"] = "root ::= " + " | ".join(json.dumps(x,ensure_ascii=False) for x in choices)
        if json_schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"schema": json_schema, "strict": True}
            }
        started = time.perf_counter()
        try:
            response = _request("/v1/chat/completions", payload, timeout=90)
        except (URLError, TimeoutError) as exc:
            raise RuntimeError("Local model request failed or timed out.") from exc
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        usage = response["usage"]
        text = response["choices"][0]["message"]["content"]
        return {"text": text, "input_tokens": int(usage["prompt_tokens"]),
                "output_tokens": int(usage["completion_tokens"]),
                "model": response["model"], "latency_ms": elapsed,
                "startup_ms": startup_ms, "finish_reason": response["choices"][0]["finish_reason"],
                "external_api_cost_usd": 0.0,
                "timings": response.get("timings", {})}

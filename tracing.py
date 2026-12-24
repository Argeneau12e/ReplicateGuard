"""ReplicateGuard tracing, using Sentry's GenAI semantic conventions.

SENTRY_DSN enables real telemetry. Without it, the same instrumented control
flow executes with no Sentry client, no trace ID, and no outbound telemetry.
A generated trace ID or completed SDK flush is not proof of Sentry ingestion.
Only report trace evidence after verifying it in the actual Sentry dashboard.
"""
from __future__ import annotations

import json
import math
import os
import re
import threading
from contextlib import contextmanager
from importlib.metadata import PackageNotFoundError, version
from typing import Any, Iterator, Mapping

AGENT_NAME = "ReplicateGuard"
SDK_RECOMMENDED = "3.1.0"
SPANS = {"agent": "invoke_agent", "invoke_agent": "invoke_agent",
         "chat": "chat", "model": "chat", "tool": "execute_tool",
         "execute_tool": "execute_tool"}
STAGES = frozenset({"validation", "guard", "repair", "experiment"})
_OPAQUE_IDENTIFIER = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_TRACING_LOCK = threading.Lock()
_CLIENT_CONFIG: tuple[Any, ...] | None = None


def sdk_version() -> str | None:
    """Return actual installed version (not the recommended pin)."""
    try:
        return version("sentry-sdk")
    except PackageNotFoundError:
        return None


def _attributes(items: Mapping[str, Any] | None) -> dict[str, Any]:
    if not items:
        return {}
    # Sentry attributes are primitive values; the GenAI message and tool
    # conventions require stringified JSON for complex values. Never log
    # the values here and never implicitly serialize arbitrary objects.
    result = {}
    for k, v in items.items():
        if not isinstance(k, str):
            raise TypeError("span attribute names must be strings")
        if v is None:
            continue
        if isinstance(v, (dict, list, tuple)):
            v = json.dumps(v, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        if not isinstance(v, (str, bool, int, float)):
            raise TypeError(f"unsupported span attribute type: {type(v).__name__}")
        if isinstance(v, float) and not math.isfinite(v):
            raise ValueError("span numeric attributes must be finite")
        result[k] = v
    return result


def _identifier(value: str, field: str) -> str:
    """Permit opaque IDs, not free-form text, emails or URLs."""
    if not isinstance(value, str) or not _OPAQUE_IDENTIFIER.fullmatch(value):
        raise ValueError(f"{field} must be a short opaque identifier")
    return value


def messages(role: str, content: str) -> str:
    """Encode a text-only message in the documented GenAI message format."""
    return json.dumps([{"role": role, "parts": [{"type": "text", "content": content}]}],
                      ensure_ascii=False)


class Span:
    """Stable adapter for the streamed spans API and true offline operation."""

    def __init__(self, underlying: Any = None, *, allow_genai: bool = True) -> None:
        self._underlying = underlying
        self._allow_genai = allow_genai
        self._status = "ok"

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = value
        if self._underlying is not None:
            # Sentry streamed Span status vocabulary is "ok" and "error".
            self._underlying.status = value

    def set_status(self, status: str) -> None:
        self.status = status

    def set_attribute(self, key: str, value: Any) -> None:
        if not self._allow_genai and isinstance(key, str) and (key.startswith("gen_ai.") or key == "sentry.op"):
            raise ValueError("custom stages cannot overwrite operation or GenAI attributes")
        data = _attributes({key: value})
        if self._underlying is not None:
            for attr, attr_value in data.items():
                self._underlying.set_attribute(attr, attr_value)

    set_data = set_attribute

    def set_error(self, error_type: str) -> None:
        self.status = "error"
        self.set_attribute("error.type", error_type)


def _scrub_span(span: dict[str, Any], _hint: Any) -> dict[str, Any]:
    """Remove incidental host/argv data from our synthetic experiments."""
    attrs = span.get("attributes")
    if isinstance(attrs, dict):
        attrs.pop("process.command_args", None)
        attrs.pop("server.address", None)
    return span


def _start_sdk(dsn: str, transport: Any = None) -> tuple[Any, Any, str]:
    """Use SDK 3.x, or documented 2.64+ stream mode if that is installed."""
    global _CLIENT_CONFIG
    installed = sdk_version()
    if not installed:
        raise RuntimeError("SENTRY_DSN set but sentry-sdk is not installed.")
    try:
        major, minor = (int(x) for x in installed.split(".")[:2])
    except (ValueError, IndexError) as e:
        raise RuntimeError(f"Cannot identify installed sentry-sdk version: {installed}") from e
    from sentry_sdk import traces as streaming_api  # supported in 2.64+
    import sentry_sdk as sdk
    if major == 3:
        api, mode = sdk, "sentry-sdk-3"
        extra: dict[str, Any] = {}
    elif major == 2 and minor >= 64:
        api, mode = streaming_api, "sentry-sdk-2-stream"
        extra = {"trace_lifecycle": "stream", "send_default_pii": False}
    else:
        raise RuntimeError("ReplicateGuard requires Sentry Python 3.x or 2.64+ stream mode")
    # Use an isolated project-specific SDK client; prevent duplicate model
    # spans or incidental host HTTP/logging instrumentation.
    release = os.environ.get("SENTRY_RELEASE", "replicateguard@1")
    environment = os.environ.get("SENTRY_ENVIRONMENT", "hackathon")
    config = (dsn, id(transport), release, environment)
    with _TRACING_LOCK:
        if config != _CLIENT_CONFIG:
            kwargs = dict(
                dsn=dsn,
                traces_sample_rate=1.0,
                release=release,
                environment=environment,
                default_integrations=False,
                auto_enabling_integrations=False,
                before_send_span=_scrub_span,
                data_collection={"gen_ai": {"inputs": False, "outputs": False}},
                **extra,
            )
            if transport is not None:
                kwargs["transport"] = transport
            sdk.init(**kwargs)
            _CLIENT_CONFIG = config
    return sdk, api, f"{mode}:{installed}"


class TraceRun:
    """Logical agent run. No fake IDs or implied receipt in offline mode."""

    def __init__(self, mode: str, case_id: str, conversation_id: str, *,
                 sdk: Any = None, api: Any = None, tracing_backend: str = "offline",
                 experiment_id: str | None = None, variant: str | None = None) -> None:
        self.mode = _identifier(mode, "mode")
        self.case_id = _identifier(case_id, "case_id")
        self.conversation_id = _identifier(conversation_id, "conversation_id")
        self.experiment_id = _identifier(experiment_id if experiment_id is not None else "replicateguard-default", "experiment_id")
        self.variant = _identifier(variant if variant is not None else mode, "variant")
        self.trace_id: str | None = None
        self.sdk = sdk
        self.api = api
        self.enabled = sdk is not None
        self.tracing_backend = tracing_backend
        self.root_span: Span | None = None
        self._closed = False
        self._flush_state = "offline: no telemetry" if sdk is None else "not_flushed"

    @property
    def experiment_attributes(self) -> dict[str, str]:
        return {
            "replicateguard.mode": self.mode,
            "replicateguard.case_id": self.case_id,
            "replicateguard.conversation_id": self.conversation_id,
            "replicateguard.experiment_id": self.experiment_id,
            "replicateguard.variant": self.variant,
        }

    @property
    def common(self) -> dict[str, str]:
        return {
            **self.experiment_attributes,
            "gen_ai.agent.name": AGENT_NAME,
            "gen_ai.conversation.id": self.conversation_id,
            "gen_ai.pipeline.name": "replicateguard",
        }

    @contextmanager
    def span(self, kind: str, name: str,
             attributes: Mapping[str, Any] | None = None) -> Iterator[Span]:
        """Measure one real operation. Model and tool spans should be siblings.

        Supply only sanitized synthetic experiment inputs and actual token
        counts. If an operation returns an application error rather than
        raising, use span.set_error("ErrorType") to record it as a failure.
        """
        if self._closed:
            raise RuntimeError("cannot start spans after trace_run exits")
        if kind not in SPANS:
            raise ValueError(f"unsupported GenAI span kind: {kind}")
        op = SPANS[kind]
        supplied = _attributes(attributes)
        # Names and op are enforced to keep the Sentry AI dashboard semantics.
        attrs = {**supplied, **self.common, "sentry.op": f"gen_ai.{op}",
                 "gen_ai.operation.name": op}
        if op == "chat":
            attrs.setdefault("gen_ai.request.model", name)
        elif op == "execute_tool":
            attrs.setdefault("gen_ai.tool.name", name)
        with self._operation_span(f"{op} {name}", attrs, allow_genai=True) as span:
            yield span

    @contextmanager
    def _operation_span(self, name: str, attributes: Mapping[str, Any], *,
                        allow_genai: bool) -> Iterator[Span]:
        if not self.enabled:
            span = Span(allow_genai=allow_genai)
            try:
                yield span
            except Exception as exc:
                span.set_error(type(exc).__name__)
                raise
            return
        assert self.api is not None
        with self.api.start_span(name=name, attributes=attributes) as sdk_span:
            span = Span(sdk_span, allow_genai=allow_genai)
            try:
                yield span
            except Exception as exc:
                span.set_error(type(exc).__name__)
                # Do not attach raw error text; a provider may include secrets.
                raise

    @contextmanager
    def stage(self, kind: str, name: str,
              attributes: Mapping[str, Any] | None = None) -> Iterator[Span]:
        """Measure a real application stage, not a synthetic LLM/tool call.

        Valid kinds: validation, guard, repair, experiment. Stages remain
        nested in the current active trace span. They carry experiment and
        case metadata, but never GenAI attributes (avoids counting the
        same model tokens or tool call twice). Use an accepted/rejected
        outcome for an expected policy result, and error status only for
        an actual failed operation.
        """
        if self._closed:
            raise RuntimeError("cannot start stages after trace_run exits")
        if kind not in STAGES:
            raise ValueError("unsupported ReplicateGuard stage")
        name = _identifier(name, "stage name")
        supplied = _attributes(attributes)
        if any(key.startswith("gen_ai.") or key == "sentry.op" for key in supplied):
            raise ValueError("custom stages cannot carry GenAI attributes or override operation")
        attrs = {**supplied, **self.experiment_attributes,
                 "sentry.op": f"replicateguard.{kind}",
                 "replicateguard.stage": kind,
                 "replicateguard.stage.name": name}
        with self._operation_span(f"{kind} {name}", attrs, allow_genai=False) as span:
            yield span

    def set_attribute(self, key: str, value: Any) -> None:
        """Record final result/message on the enclosing agent span."""
        if self.root_span is not None:
            self.root_span.set_attribute(key, value)

    def flush(self, timeout: float = 15.0) -> str:
        """Drain SDK queues, never claim trace delivery without dashboard proof."""
        if not self.enabled:
            return self._flush_state
        if self._flush_state != "not_flushed" and self._closed:
            return self._flush_state
        self.sdk.flush(timeout=timeout)
        self._flush_state = "sdk_flush_requested; ingestion_unverified"
        return self._flush_state


@contextmanager
def trace_run(mode: str, case_id: str, conversation_id: str, *,
              experiment_id: str | None = None, variant: str | None = None,
              transport: Any = None) -> Iterator[TraceRun]:
    """Wrap the complete agent run; automatically end and flush its trace.

    Optional transport is for unit testing. Never use a test transport as
    evidence of live Sentry delivery. For a real run, leave it unset.
    """
    # Validate the metadata before SDK initialization or any telemetry.
    experiment = experiment_id if experiment_id is not None else os.environ.get("REPLICATEGUARD_EXPERIMENT_ID", "replicateguard-default")
    mode = _identifier(mode, "mode")
    case_id = _identifier(case_id, "case_id")
    conversation_id = _identifier(conversation_id, "conversation_id")
    experiment = _identifier(experiment, "experiment_id")
    variant = _identifier(variant if variant is not None else mode, "variant")
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    if not dsn:
        if transport is not None:
            raise ValueError("test transport requires explicit test SENTRY_DSN")
        run = TraceRun(mode, case_id, conversation_id, experiment_id=experiment, variant=variant)
        try:
            with run.span("invoke_agent", AGENT_NAME) as span:
                run.root_span = span
                yield run
        finally:
            run._closed = True
            run.flush()
        return

    sdk, api, backend = _start_sdk(dsn, transport)
    if transport is not None:
        backend += ":test_transport"
    run = TraceRun(mode, case_id, conversation_id, sdk=sdk, api=api, tracing_backend=backend,
                   experiment_id=experiment, variant=variant)
    try:
        # Fresh scope + propagation context = one distinct trace per run.
        with sdk.new_scope():
            api.new_trace()
            with run.span("invoke_agent", AGENT_NAME) as span:
                run.root_span = span
                traceparent = api.get_traceparent()
                if traceparent:
                    candidate = traceparent.split("-", 1)[0].lower()
                    if len(candidate) == 32 and candidate != "0" * 32:
                        try:
                            int(candidate, 16)
                        except ValueError:
                            pass
                        else:
                            run.trace_id = candidate
                if run.trace_id is None:
                    raise RuntimeError("Sentry enabled but no valid trace ID was created")
                yield run
    finally:
        run._closed = True
        # Ensure the root span ended before the last flush.
        run._flush_state = "not_flushed"
        run.flush()

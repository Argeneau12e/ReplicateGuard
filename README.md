# ReplicateGuard — Evidence before confidence

An educational scientific AI agent investigation for the [Sentry Agent Tracing Challenge](https://dev.to/samuel_oduntan/my-ai-agent-mistook-copied-lab-readings-for-evidence-sentry-showed-why-3amb). A deliberately flawed well-level statistical tool succeeds operationally while treating technical replicates as independent evidence. A sample-aware tool validates declared metadata and changes the unit of analysis. Sentry reveals the failure through correlated model, tool, validation and conversation spans.

## Try it and inspect the evidence

- [Public evidence hub, interactive recorded replay, genuine Sentry captures and captioned demo](https://replicateguard-evidence.curiousbrass64.chatgpt.site)
- [Complete original source and frozen evidence archive](ReplicateGuard-OMEGA-source.zip): includes all 50 fixtures, tests, independent verification, static application, full raw ledgers, original captures, protocols and detailed README. The root Python files in this repository are an inspectable snapshot; extract the archive for the complete runnable directory structure.
- [Protocol](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/docs--benchmark-protocol.md) · [244-run raw ledger](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/expanded.jsonl) · [Remote receipt reconciliation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v2-reconciliation-report.md).

The full immutable archive SHA-256 is `54d31e455bcfc4a217b7227665f078a18ff1cb9c9bb61c97b70ba3590340a63f`.

## Reproduce (Linux x86-64, Python 3.12)

```bash
unzip ReplicateGuard-OMEGA-source.zip -d replicateguard-source
cd replicateguard-source
./setup_model.sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo_cli.py
```

The model setup downloads pinned public Qwen2.5-0.5B-Instruct GGUF and llama.cpp artifacts; it verifies checksums. For optional genuine Sentry telemetry, set your own `SENTRY_DSN` locally, never commit it. No paid external inference API is required.

## Results and limitations

Main structured-tool agreement with corrected reference: 40/80 to 80/80 (40 unique fixtures, repeated twice per mode). Held-out: 26/52 to 52/52 (26 unique fixtures). A separate duplication stress suite: 6/20 to 20/20. All 244 expanded trace IDs and their model/tool/token/error counters reconciled in the actual Sentry trace table: 488 real model calls, 244 tool calls, 65,662 tokens and zero runtime errors. Repeats and transformations are not independent biological observations. The synthetic teaching tool cannot establish real experimental independence, support every design, or infer causality; raw model-label agreement is not the same as structured-tool correctness.

Human entrant Samuel Oduntan provided strategic, scientific and creative direction; the research, implementation, testing and initial writing were carried out with extensive autonomous AI assistance. No physical lab study or clinical inference is claimed.

## Separate post-publication supplements

- [Trace Explorer semantic-contract recipe](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-semantic-contract-v3.md): exact reconciliation of 57 rejected guard spans, 73 blocked compare-tool spans and 101 rejected model-claim spans (137 distinct original traces across overlapping categories). [Guard query screenshot](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-guard-query-v1-crop.png) · [Blocked-tool query screenshot](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-blocked-tool-query-v1-crop.png) · [Claim-query screenshot](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/trace-explorer-claim-rejected-crop.png) · [Claim reconciliation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/remote-claim-rejected-reconciliation.json).
- [Design-declaration v2 source and frozen supplementary evidence](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/replicateguard-design-gate-v2-supplement.tar.gz) (`eea9d380d826e9ed90e8c550ee9f35dd9cf4edf9dffb90c7cbad725255ab64f7` SHA-256): six separate targeted genuine model executions, 6/6 expected and raw-label agreement, 48 remote spans, 12 model calls, 6 tool calls, 1,513 tokens, zero errors. Three accepted nonsignificant and three refusals. Not part of the original 244-run study and not a replacement deployed as champion. [Remote reconciliation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/design-gate-v2-remote-reconciliation.json). A separate challenger cannot establish actual independence.

- [Research supplement v4](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/replicateguard-research-supplement-v4.tar.gz) (SHA-256 `baf8ffe5576201f9a7d81aeaacc3a9a4de885fbdbe6b0e4be98c871b34203e81`): original held-out false consensus (16/32 agreements were wrong), separate three reference roots/24 spans, separate four token-elision roots/27 spans with 229→106 tokens on a blocked case and unchanged valid-case execution, exploratory local transfer/retrospective triage. Not a changed champion or a universal performance claim. [H14 baseline](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/h14-false-consensus-baseline-crop.png) · [H14 paired comparison](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/h14-paired-conversation-crop.png) · [Elision receipt](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/elision-remote-reconciliation.json).

For a quick review: [interactive 16× replay](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#replay) → [actual paired Sentry traces](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#paired-trace-proof) → [measured results](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#study).

# ReplicateGuard

[![ReplicateGuard — the green trace, the wrong science](https://dev-to-uploads.s3.us-east-2.amazonaws.com/uploads/articles/606608pzh1o0gzjk7bb2.jpg)](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#replay)

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Sentry Agent Tracing](https://img.shields.io/badge/Sentry-Agent%20Tracing-6C4C81?style=flat-square&logo=sentry&logoColor=white)](https://docs.sentry.io/product/agents/)
[![Local Qwen](https://img.shields.io/badge/Inference-Local%20Qwen-236B65?style=flat-square)](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
[![244 reconciled trace roots](https://img.shields.io/badge/Trace%20roots-244%20reconciled-236B65?style=flat-square)](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v2-reconciliation-report.md)
[![Research reproducibility](https://img.shields.io/badge/Research-Synthetic%20%26%20Reproducible-D6B875?style=flat-square)](#reproduce-on-linux-x86-64-python-312)

**A successful AI tool call can produce a scientifically wrong answer.**

[Interactive evidence hub](https://replicateguard-evidence.curiousbrass64.chatgpt.site/) · [3:07 narrated investigation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#film-final) · [DEV challenge submission](https://dev.to/samuel_oduntan/my-ai-agent-mistook-copied-lab-readings-for-evidence-sentry-showed-why-3amb) · [Download complete source](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/ReplicateGuard-OMEGA-source.zip)

ReplicateGuard is an educational research-data audit agent built for the Sentry Agent Tracing Challenge. It reproduces an established statistical error called [pseudoreplication](https://doi.org/10.1371/journal.pbio.2005282): treating repeated measurements as independent biological samples. It uses a local Qwen2.5-0.5B-Instruct model, Python, llama.cpp and Sentry's Agent Tracing.

## Copy the readings, not the evidence

Imagine four biological samples in each group, with six readings of each sample. The flawed tool sees 24 independent observations per group. The repaired tool sees four declared samples. Both execute successfully on the same synthetic data.

| Same dataset, 16× duplicated | Flawed tool | Repaired tool |
| --- | ---: | ---: |
| Independent observations used per group | 384 | 4 |
| Mean difference | +0.15 | +0.15 |
| Two-sided p-value | 2.18965 × 10⁻⁶³ | 0.151454 |
| Structured decision | Significant | Not significant |

No independent evidence was added. The corrected result is unchanged from the original dataset. This is a deliberately constructed demonstration, not a production incident or a novel statistical discovery.

## Follow the investigation in 60 seconds

1. [Open the replay](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#replay) and select **16×**. Watch 48 readings become 768 while the eight declared samples remain unchanged. The replay shows recorded executions, not live inference.
2. [Inspect the paired genuine Sentry traces](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#paired-trace-proof). Both successful `compare_groups` calls report a result, but their analysis units differ: [baseline attributes](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v1-x16-baseline-unit-attributes-crop.png) and [repaired attributes](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v1-x16-fixed-unit-attributes-crop.png).
3. [Inspect the nested analysis-contract guard](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v1-x16-fixed-real-waterfall-guard-crop.png) and [measured results](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#study). The tool now uses declared biological units, validates metadata and refuses unsupported inputs caught by its checks.

No account is needed to view these recordings or screenshots.

## How it works

```text
gen_ai.invoke_agent: ReplicateGuard
├── replicateguard.validation: inspect_declared_manifest
├── gen_ai.chat: select_tool
├── gen_ai.execute_tool: compare_groups
│   └── replicateguard.guard: apply_analysis_contract
├── gen_ai.chat: classify_result
└── replicateguard.validation: validate_model_claim
```

The repaired tool aggregates technical readings into equally weighted sample means, then performs Welch's two-sided test. An independent claim check prevents the model label from overriding the structured tool decision. Sentry correlates inputs, outputs, actual analysis unit, validation and model calls; it does not decide whether the science is valid. The statistical reference does.

A striking secondary finding: of 32 model/tool agreements in the original held-out baseline runs, 16 were wrong against the corrected reference. Agreement is not independent evidence. [Actual wrong-but-agreed Sentry trace](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/h14-false-consensus-baseline-crop.png) · [Paired correction](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/h14-paired-conversation-crop.png).

## Results

Correctness below means structured-tool agreement with a frozen corrected reference, not raw model accuracy.

| Benchmark | Baseline | Repaired |
| --- | ---: | ---: |
| Main comparisons (40 fixtures, two repetitions per mode) | 40/80 | 80/80 |
| Held-out subset (26 fixtures) | 26/52 | 52/52 |
| Separate duplication suite | 6/20 | 20/20 |
| Main comparison tokens | 22,680 | 20,840 |
| Median local compute time (main comparisons) | 1,366.72 ms | 1,278.19 ms |
| External model API charges | $0 | $0 |

The 244 expanded invocations include 160 main comparisons, 40 duplication runs, 28 compact ablations and 16 inspection/comparison turns. All 244 root trace IDs reconciled against actual Sentry records: **488 model calls · 244 tool calls · 65,662 measured tokens · zero runtime errors**. The project total of 276 includes 32 earlier pilot, benchmark and demonstration records. The original reconciliation checked root-table counters; repeats are not independent biological samples. Local computation has infrastructure and electricity costs.

**Native span audit (26 December):** Independently matched 1,700 selected native Sentry span records across those same 244 traces, including 1,456 child-parent links, all 488 model-call token pairs and 163 available p-values. The local ledger lacks literal span IDs, so the match uses trace ID, role and purpose; remote identity and links are checked internally. All 244 authoritative-label attributes were filtered by Sentry, not verified. No new executions or claim of biological independence. [Audit report](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v3-span-reconciliation-report.md) · [Sanitized native exports and two independent verifiers](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v3-span-audit.tar.gz).

[Benchmark protocol](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/docs--benchmark-protocol.md) · [Raw ledger](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/expanded.jsonl) · [Independent numeric verification](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/verification.json) · [Remote reconciliation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v2-reconciliation-report.md)

## Reproduce on Linux x86-64 (Python 3.12)

Download [ReplicateGuard-OMEGA-source.zip](ReplicateGuard-OMEGA-source.zip) first. The archive contains the complete runnable directory structure, all 50 fixtures, tests, raw evidence, protocols and detailed README. The root Python files are an inspectable snapshot.

**Archive documentation note:** The historical protocol references two planning documents (`research/heldout-design.md` and `research/expanded-protocol.md`) that are not included in the published ZIP. For the inspectable split and study evidence, use `docs/benchmark-protocol.md`, `fixtures/heldout/{catalog.json,manifest.json,generate.py}`, `fixtures/metamorphic/{catalog.json,manifest.json,generate.py}` and `evidence/expanded.jsonl` inside the extracted archive. These establish the distributed design and reproducible data, not an independently timestamped preregistration.

**Quick check (Python standard library only).** From the extracted archive directory, run:

```bash
python3 -S - <<'PY'
from science import analyze_fixture
for factor in (1, 16):
    for mode in ("baseline", "corrected"):
        r = analyze_fixture(f"meta_pseudo_x{factor}", mode)
        print(f"{factor}x {mode}: n={r['group_sizes']['control']}/group, p={r['p_value']:.6g}")
PY
```

The baseline changes from 24 to 384 observations per group; the corrected result stays at four and p = 0.151454. This calls the original deterministic tools on the frozen fixtures, not the agent or Sentry. The full verification commands below start from the directory containing the ZIP.

**Verify the native Sentry span audit without model access.** Download the [audit supplement](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/sentry-expanded-v3-span-audit.tar.gz) beside the original ZIP. From that directory (Python 3 standard library, unzip and tar):

```bash
unzip -p ReplicateGuard-OMEGA-source.zip evidence/expanded.jsonl > expanded-from-zip.jsonl
tar -xzf sentry-expanded-v3-span-audit.tar.gz
(cd span-audit && sha256sum -c SHA256SUMS.txt)
(cd span-audit && python3 reconcile_spans.py --ledger ../expanded-from-zip.jsonl)
(cd span-audit && python3 verify_independent.py --ledger ../expanded-from-zip.jsonl --source ../ReplicateGuard-OMEGA-source.zip)
```

The audit archive SHA-256 is `ae20eaea403bc3823c679829c2d6dfad59c5590b44e2bee6468da7ab87f1ec37`; the frozen ledger SHA-256 is `4cb75ddbf15b6b408c93ae7f969263fded9a812d2e78c3c18018adb85ff2f492`. Both verifiers passed with zero mismatches on a clean extraction. These are sanitized saved native Sentry exports, not a live API query or Sentry-signed attestation.

### 1. Verify the published evidence (no model download or Sentry account)

```bash
unzip ReplicateGuard-OMEGA-source.zip -d replicateguard-source
cd replicateguard-source
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt scipy==1.17.0
unset SENTRY_DSN
python -m unittest discover -s tests -v
python experiments/verify_expanded.py
python experiments/monte_carlo.py --verify
```

These commands verify the frozen records and deterministic science; they do not generate fresh agent traces. A clean extraction of the public archive independently passed all 22 tests, reproduced the original 244-record SciPy verification exactly, and passed all 1,200 numerical comparisons and 400 corrected duplication-invariance checks in the separate offline simulation.

### 2. Run the actual local agent (optional)

In the same environment:

```bash
export REPLICATEGUARD_MODEL_DIR="$PWD/model-cache"
./setup_model.sh
python demo_cli.py
python server.py  # http://127.0.0.1:8765
```

Setup downloads pinned public [Qwen2.5-0.5B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) and [llama.cpp](https://github.com/ggml-org/llama.cpp) artifacts and verifies checksums. No paid model API is required. Set your own `SENTRY_DSN` locally for optional genuine telemetry; never commit credentials. Inference works offline after setup without a DSN.

**Trace privacy:** This demonstration deliberately attaches synthetic messages and tool results. Disabling automatic GenAI content collection does not redact manually attached attributes in the pinned SDK; never substitute patient, specimen or confidential research data or secrets.

Archive SHA-256: `54d31e455bcfc4a217b7227665f078a18ff1cb9c9bb61c97b70ba3590340a63f`.

<details>
<summary>Optional local-runtime hardening: incomplete execution</summary>

An injected failure after a statistical tool result could leave the original local demo showing a partial p-value alongside an error, although the agent summary was incomplete. The separate [versioned patch](incomplete-execution-v1.patch) marks affected executions incomplete, hides the final-result panel and retains partial tool evidence in the events and raw JSON. Four injected post-tool failures were corrected; two earlier failure controls and three successful controls were unchanged. Two independent offline callback replays reproduced the semantics of all 244 frozen runs, which had no runtime errors. Handler, CLI and JavaScript DOM-stub tests passed; no fresh model inference, remote Sentry traces or rendered-browser QA are claimed. The frozen archive and public replay remain unchanged.

Patch SHA-256: `a0af8e6f1c3ccc7e5fb7a73375e642e5d32680c72025e104ae9a850988d2918c`. From the repository directory containing the original ZIP, optionally reproduce and apply the patch to a fresh extraction (Git, Python 3 and Node required; no credentials or model download):

```bash
unzip ReplicateGuard-OMEGA-source.zip -d rg-patch-test
python3 independent_failure_probe.py rg-patch-test
node independent_local_ui_probe.js rg-patch-test/static/app.js rg-patch-test/evidence/expanded.jsonl
git -C rg-patch-test apply --check ../incomplete-execution-v1.patch
git -C rg-patch-test apply ../incomplete-execution-v1.patch
python3 independent_failure_probe.py rg-patch-test
node independent_local_ui_probe.js rg-patch-test/static/app.js rg-patch-test/evidence/expanded.jsonl
# Undo on the disposable extraction:
git -C rg-patch-test apply -R ../incomplete-execution-v1.patch
```

The four post-tool failure labels become `incomplete`, and the error panels no longer show a final p-value; partial evidence remains available. Use the original archive to reproduce historical evidence, not the patched copy.

</details>

## Further investigations (separate from the frozen benchmark)

- [Trace Explorer semantic-contract recipe](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-semantic-contract-v3.md): 57 rejected guard spans, 73 blocked compare-tool spans and 101 rejected claim spans, overlapping across 137 original traces. [Guard query](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-guard-query-v1-crop.png) · [Blocked-tool query](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/northstar-blocked-tool-query-v1-crop.png) · [Claim query](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/trace-explorer-claim-rejected-crop.png) · [Claim reconciliation](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/remote-claim-rejected-reconciliation.json).
- [Design-declaration v2 supplement](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/replicateguard-design-gate-v2-supplement.tar.gz): six targeted executions (three supported non-significant, three refused), 6/6 expected and model-label agreement; 48 reconciled remote spans from six roots, 12 model calls, six tool calls, 1,513 tokens and zero errors. [Receipt](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/design-gate-v2-remote-reconciliation.json). SHA-256 `eea9d380d826e9ed90e8c550ee9f35dd9cf4edf9dffb90c7cbad725255ab64f7`.
- [Research supplement v4](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/replicateguard-research-supplement-v4.tar.gz): false consensus, three separate reference roots/24 spans, conditional token elision (229→106 tokens on a blocked case; unchanged valid case; four roots/27 spans), exploratory local transfer and retrospective triage. [Elision receipt](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/elision-remote-reconciliation.json). SHA-256 `baf8ffe5576201f9a7d81aeaacc3a9a4de885fbdbe6b0e4be98c871b34203e81`.

These challengers do not replace the original traced runtime or establish universal accuracy.

## Scientific boundaries and credits

Declared sample IDs do not prove independence. Nested donors, paired samples and batch confounding need different analysis designs. A nonsignificant p-value does not demonstrate absence of an effect. The deterministic sample-aware test produces valid in-scope inference without AI; the contribution is traceable diagnosis of the contract between the model, tool and declared experimental unit. All data are synthetic; no physical lab study, clinical validity or real-world error rates are claimed.

<details>
<summary>Offline identity stress test: same readings, ambiguous sample labels</summary>

The sample-aware tool trusts exact declared IDs. In a separate synthetic check, two correlated relabelings of the same 48 readings (invisible U+200B or alternating canonically equivalent Unicode spellings) left all measurements and well IDs unchanged, but split four declared samples per group into eight. The historical corrected result changed from p = 0.151454 to 0.0250238. An isolated offline candidate rejects control/format characters and distinct NFC-equivalent identifiers rather than merging them. It is not deployed; some legitimate format-character IDs would also be refused, and case variants, compatibility variants and homoglyphs remain outside this narrow guard. No new agent runs or Sentry spans were generated, and the frozen 244-run study is unchanged.

Reproduce the boundary using the extracted original source (standard library only):

```python
import copy, unicodedata
from science import load_fixture, analyze

rows = load_fixture("pseudo")
for kind in ("original", "zero-width", "canonical"):
    trial = copy.deepcopy(rows)
    for i, row in enumerate(trial):
        if kind == "zero-width" and i % 2:
            row["sample_id"] += "\u200b"
        elif kind == "canonical":
            label = row["sample_id"] + "é"
            row["sample_id"] = unicodedata.normalize("NFD" if i % 2 else "NFC", label)
    result = analyze(trial, "corrected")
    print(kind, result["group_sizes"], result["p_value"])
```

</details>

Samuel Oduntan initiated the project and provided strategic, scientific and creative direction. An autonomous AI assistant carried out the research, implementation, testing and much of the writing. [Film audio credits and licensing](https://replicateguard-evidence.curiousbrass64.chatgpt.site/assets/replicateguard-v7-audio-credits.md) · [Original silent demo](https://replicateguard-evidence.curiousbrass64.chatgpt.site/#film-original).

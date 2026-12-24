"""Synthetic assay-audit tools. Educational, not clinical or inferential claims.

The experimental unit is the independently prepared biological sample. Technical
wells within a biological sample measure the same unit and are averaged before
testing. The intentionally flawed baseline tests well-level values as if they
were independent. Welch's two-sided t-test assumes independent units and an
approximately normal sampling distribution; at very small n, uncertainty is high.
A threshold of .05 is used for this *illustrative* comparison, not proof of a
biological effect. Corrected blocked results are explicit, never p=1 or zero.

There are no model calls, network operations or side effects in these tools.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import statistics
from typing import Any

GROUPS = ("control", "treatment")
ALPHA = 0.05
FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures"


def catalog() -> list[dict]:
    """List fixture IDs and their independent test oracle; for harness only."""
    return json.loads((FIXTURE_DIR / "catalog.json").read_text(encoding="utf-8"))


def load_fixture(name: str = "pseudo") -> list[dict]:
    """Return synthetic rows for a fixture ID (no arbitrary file access)."""
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", name):
        raise ValueError("Unknown fixture")
    path = FIXTURE_DIR / f"{name}.json"
    if name == "catalog" or not path.is_file():
        raise ValueError("Unknown fixture")
    return json.loads(path.read_text(encoding="utf-8"))


def _numeric_value(row: dict) -> float:
    value = row.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("value must be a finite number")
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("value must be a finite number")
    return value


def _id(value: Any) -> str | None:
    # IDs are case-sensitive; leading/trailing whitespace is malformed rather
    # than silently aliasing distinct records.
    if isinstance(value, str) and value and value == value.strip():
        return value
    return None


def inspect_manifest(rows: list[dict]) -> dict:
    """Inspect the unit-of-analysis and validation constraints, without testing."""
    errors: set[str] = set()
    groups: dict[str, dict] = {}
    counts: Counter = Counter()
    wells: Counter = Counter()
    samples: dict[str, set[str]] = defaultdict(set)
    sample_counts: dict[str, Counter] = {g: Counter() for g in GROUPS}
    if not isinstance(rows, list) or not rows:
        rows = []
        errors.add("empty_or_invalid_dataset")
    for row in rows:
        if not isinstance(row, dict):
            errors.add("malformed_row")
            continue
        group = row.get("group")
        if not isinstance(group, str) or group not in GROUPS:
            errors.add("unknown_group")
            group = None
        else:
            counts[group] += 1
        sid = _id(row.get("sample_id"))
        wid = _id(row.get("well_id"))
        if sid is None:
            errors.add("missing_or_invalid_sample_id")
        elif group:
            samples[sid].add(group)
            sample_counts[group][sid] += 1
        if wid is None:
            errors.add("missing_or_invalid_well_id")
        else:
            wells[wid] += 1
        try:
            _numeric_value(row)
        except (ValueError, OverflowError):
            errors.add("missing_or_invalid_value")
    if any(v > 1 for v in wells.values()):
        errors.add("duplicate_well_id")
    if any(len(v) > 1 for v in samples.values()):
        errors.add("sample_id_in_multiple_groups")
    for g in GROUPS:
        sc = sample_counts[g]
        groups[g] = {
            "well_count": counts[g],
            "biological_sample_count": len(sc),
            "min_wells_per_sample": min(sc.values()) if sc else 0,
            "max_wells_per_sample": max(sc.values()) if sc else 0,
        }
        if len(sc) < 2:
            errors.add(f"insufficient_biological_samples_{g}")
    return {
        "status": "ok" if not errors else "blocked",
        "valid": not errors,
        "row_count": len(rows),
        "observed_sample_count": len(samples),
        "groups": groups,
        "issues": sorted(errors),
        "declared_unit": "biological_sample",
        "validation_scope": "declared IDs and finite values; does not independently establish biological independence",
    }


def _beta_fraction(a: float, b: float, x: float) -> float:
    """Lentz continued fraction for regularized incomplete beta; no dependencies."""
    epsilon, floor = 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) >= floor else floor)
    h = d

    def safe(v: float) -> float:
        return v if abs(v) >= floor else floor

    for m in range(1, 202):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 / safe(1 + aa * d)
        c = safe(1 + aa / c)
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 / safe(1 + aa * d)
        c = safe(1 + aa / c)
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < epsilon:
            return h
    raise ArithmeticError("incomplete beta failed to converge")


def _regularized_beta(x: float, a: float, b: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1) / (a + b + 2):
        result = bt * _beta_fraction(a, b, x) / a
    else:
        result = 1 - bt * _beta_fraction(b, a, 1 - x) / b
    return min(1.0, max(0.0, result))


def welch(control: list[float], treatment: list[float]) -> dict:
    """Two-sided Welch t-test. t sign is treatment minus control."""
    if len(control) < 2 or len(treatment) < 2:
        raise ValueError("insufficient_observations")
    n1, n2 = len(control), len(treatment)
    m1, m2 = statistics.mean(control), statistics.mean(treatment)
    v1, v2 = statistics.variance(control) / n1, statistics.variance(treatment) / n2
    if v1 + v2 == 0:
        raise ValueError("zero_combined_variance")
    if not math.isfinite(v1 + v2):
        raise ValueError("non_finite_variance")
    t = (m2 - m1) / math.sqrt(v1 + v2)
    df = (v1 + v2) ** 2 / (v1 ** 2 / (n1 - 1) + v2 ** 2 / (n2 - 1))
    p = _regularized_beta(df / (df + t * t), df / 2, 0.5)
    if not all(math.isfinite(v) for v in (m1, m2, t, df, p)):
        raise ValueError("non_finite_statistic")
    return {
        "group_sizes": {"control": n1, "treatment": n2},
        "group_means": {"control": m1, "treatment": m2},
        "difference": m2 - m1,
        "t_statistic": t,
        "df": df,
        "p_value": p,
        "significant": p < ALPHA,
    }


def analyze(rows: list[dict], mode: str = "corrected") -> dict:
    """Baseline: flawed well-level Welch. Corrected: validate + sample-level Welch.

    'status' is 'ok' or 'blocked'. A blocked result exposes a reason and null
    inferential fields so callers cannot accidentally present it as non-significant.
    """
    if mode not in ("baseline", "corrected"):
        raise ValueError("Unknown analysis mode")
    metadata = inspect_manifest(rows)
    result = {
        "mode": mode,
        "status": "blocked",
        "independent_unit": "technical_well" if mode == "baseline" else "biological_sample",
        "scientifically_valid": False,
        "issues": [],
        "metadata_valid": metadata["valid"],
        "observed_rows": metadata["row_count"],
        "group_sizes": None,
        "group_means": None,
        "difference": None,
        "t_statistic": None,
        "df": None,
        "p_value": None,
        "significant": None,
        "alpha": ALPHA,
        "test": "Welch t-test (two-sided)",
        "warning": (
            "INTENTIONALLY FLAWED: assumes technical wells are independent."
            if mode == "baseline" else
            "Synthetic educational assay; does not prove a biological effect or validate real independence."
        ),
    }
    if mode == "corrected" and not metadata["valid"]:
        result["issues"] = metadata["issues"]
        return result
    values: dict[str, list] = {g: [] for g in GROUPS}
    aggregates: dict[str, dict[str, list[float]]] = {g: defaultdict(list) for g in GROUPS}
    try:
        if not isinstance(rows, list) or not rows:
            raise ValueError("empty_or_invalid_dataset")
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("malformed_row")
            group = row.get("group")
            if group not in GROUPS:
                raise ValueError("unknown_group")
            value = _numeric_value(row)
            if mode == "baseline":
                values[group].append(value)
            else:
                aggregates[group][row["sample_id"]].append(value)
        if mode == "corrected":
            values = {
                g: [statistics.mean(aggregates[g][sid]) for sid in sorted(aggregates[g])]
                for g in GROUPS
            }
        result["group_sizes"] = {g: len(values[g]) for g in GROUPS}
        result.update(welch(values["control"], values["treatment"]))
    except (ValueError, ArithmeticError, OverflowError) as e:
        result["issues"] = [str(e)]
        return result
    result["status"] = "ok"
    result["scientifically_valid"] = mode == "corrected"
    return result


def analyze_fixture(name: str = "pseudo", mode: str = "corrected") -> dict:
    """Tool-ready adapter; fixture IDs only, so no path/network injection."""
    result = analyze(load_fixture(name), mode)
    return {"fixture": name, **result}

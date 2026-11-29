"""Offline regression comparison and development-only prompt tournament."""
import copy
import json
from pathlib import Path

from .factory import score, count
from .schema import DEF, validate


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def regression(baseline_path, candidate_path, evals_path, out_path):
    baseline = validate(load_json(baseline_path), DEF)
    candidate = validate(load_json(candidate_path), DEF)
    cases = load_json(evals_path)
    rows_a, rows_b = score(baseline, cases), score(candidate, cases)
    delta = []
    for old, new in zip(rows_a, rows_b):
        delta.append({"id": old["id"], "baseline": old["judgment"]["passed"],
                     "candidate": new["judgment"]["passed"],
                     "regression": old["judgment"]["passed"] and not new["judgment"]["passed"],
                     "improvement": not old["judgment"]["passed"] and new["judgment"]["passed"]})
    result = {"baseline_passed": count(rows_a), "candidate_passed": count(rows_b),
              "total": len(cases), "regressions": [r["id"] for r in delta if r["regression"]],
              "improvements": [r["id"] for r in delta if r["improvement"]], "cases": delta}
    Path(out_path).write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    return result


def tournament(agent_path, evals_path, variants_path, out_path):
    agent = validate(load_json(agent_path), DEF)
    if agent["profile"] != "ollama":
        raise ValueError("prompt tournament requires an Ollama agent; reference profile cannot measure prompt effects")
    cases = load_json(evals_path)
    dev = [c for c in cases if c.get("split") == "dev"]
    if not dev:
        raise ValueError("no development cases in evaluation suite")
    variants = load_json(variants_path)
    if not isinstance(variants, list) or not variants or any(not isinstance(v, dict) or not isinstance(v.get("name"), str) or not isinstance(v.get("system_prompt"), str) for v in variants):
        raise ValueError("variants must be a non-empty JSON list of {name, system_prompt} objects")
    results = []
    for variant in variants:
        candidate = copy.deepcopy(agent)
        candidate["system_prompt"] = variant["system_prompt"]
        rows = score(candidate, dev)
        results.append({"name": variant["name"], "passed": count(rows), "total": len(rows),
                       "failed_cases": [r["id"] for r in rows if not r["judgment"]["passed"]]})
    results.sort(key=lambda r: (-r["passed"], r["name"]))
    report = {"evaluation_partition": "dev only", "audit_used": False, "winner": results[0]["name"],
              "results": results, "warning": "Selection uses generated development cases only; verify on human-written cases."}
    Path(out_path).write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    return report

import copy
import json
import platform
from collections import Counter
from pathlib import Path

from .compiler import requirements, synthesize
from .corpus import digest, ingest
from .evaluation import generate, grade
from .model import PROMPTS
from .runner import answer
from .schema import DEF, SCHEMAS, arr, enum, obj, S, validate
from .model import infer, configure_budget, budget_snapshot


def dump(file, value):
    file.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )


def label_statements(facts, model):
    """Enrich free prose for indexing, but keep the literal source as the answer."""
    shape = obj(records=arr(obj(id=S, subject=S, field=S, value=S)))
    plain = [f for f in facts if f["field"] == "statement"]

    for offset in range(0, len(plain), 8):
        batch = plain[offset:offset+8]
        mapping = {f["id"]: f for f in batch}
        result = infer(model, "index", batch, shape)
        seen = set()

        for row in result["records"]:
            if row["id"] not in mapping or row["id"] in seen:
                raise ValueError("index: invented or duplicate record ID")

            seen.add(row["id"])
            f = mapping[row["id"]]

            if (row["value"] in f["quote"]
                    and (row["subject"] == f["subject"]
                         or row["subject"] in f["quote"])):
                f.update(
                    subject=row["subject"],
                    field=row["field"],
                    value=row["value"]
                )


def score(agent, cases):
    rows = []

    for c in cases:
        reply = answer(agent, c["question"])
        rows.append(dict(
            id=c["id"],
            question=c["question"],
            kind=c["kind"],
            reply=reply,
            judgment=grade(agent, c, reply)
        ))

    return rows


def count(rows):
    return sum(r["judgment"]["passed"] for r in rows)


def propose(agent, rows, used):
    groups = {}

    for r in rows:
        j = r["judgment"]
        if not j["passed"]:
            groups.setdefault(j["category"], []).append(r)

    for cat, failed in sorted(groups.items(), key=lambda t: -len(t[1])):
        opts = agent["retrieval"]
        patches = []

        if cat == "retrieval miss":
            if not opts["follow_links"] and any(
                    r["kind"] == "join" for r in failed):
                patches.append((
                    "retrieval.follow_links",
                    True,
                    "Fetch records linked by an exact entity value."
                ))

            if opts["k"] < 12:
                patches.append((
                    "retrieval.k",
                    min(opts["k"]+3, 12),
                    "Widen the evidence candidate list."
                ))

        if cat == "wrong refusal" and not opts["follow_links"] and any(
                r["kind"] == "join" for r in failed):
            patches.append((
                "retrieval.follow_links",
                True,
                "Retrieve linked evidence before abstention."
            ))

        if cat == "hallucination" and opts["min_overlap"] < 4:
            patches.append((
                "retrieval.min_overlap",
                opts["min_overlap"]+1,
                "Require stronger lexical evidence."
            ))

        if agent["profile"] == "ollama":
            clause = {
                "retrieval miss": "Check linked records before deciding evidence is absent.",
                "hallucination": "Drop any record that does not directly support the requested claim.",
                "wrong refusal": "Answer when the selected records completely resolve the question.",
                "prompt defect": "Distinguish a missing entity (clarify) from an excluded action (refuse)."
            }.get(cat)

            if clause not in agent["system_prompt"]:
                patches.append((
                    "system_prompt",
                    agent["system_prompt"] + " " + clause,
                    clause
                ))

        for path, value, reason in patches:
            if (path, str(value)) not in used:
                return cat, path, value, reason, [r["id"] for r in failed]

    return None


def build(brief, docs, out, profile="reference", model="qwen2.5:3b",
          judge_model="gemma3:4b", interactive=False, checkpoint=False,
          max_model_calls=100, max_estimated_tokens=120000, max_seconds=600):

    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    stage = "ingest"
    configure_budget(max_model_calls if profile == "ollama" else None,
                    max_estimated_tokens if profile == "ollama" else None,
                    max_seconds if profile == "ollama" else None)

    try:
        facts, sources = ingest(docs)

        dump(out/"manifest.json", dict(
            profile=profile,
            model=model if profile == "ollama" else None,
            judge_model=judge_model if profile == "ollama" else None,
            python=platform.python_version(),
            inputs=sources,
            prompts={p.name: digest(p.read_bytes())
                     for p in sorted(PROMPTS.iterdir())},
            seed=41,
            temperature=0,
            max_evaluation_rounds=3,
            budget=dict(max_model_calls=max_model_calls, max_estimated_tokens=max_estimated_tokens,
                        max_seconds=max_seconds)
        ))

        if profile == "ollama":
            label_statements(facts, model)

        stage = "intake and guard"
        req = requirements(brief.strip(), facts, profile, model, interactive)
        dump(out/"requirements.json", req)
        if checkpoint:
            print("\n[Human checkpoint: requirements]\n" + json.dumps(req, indent=2))
            if input("Approve requirements and evidence coverage? [y/N] ").strip().lower() != "y":
                raise RuntimeError("human checkpoint rejected requirements; build stopped")
            dump(out/"checkpoint-requirements.json", dict(approved=True))

        stage = "synthesis"
        agent = synthesize(req, facts, profile, model, judge_model)
        dump(out/"initial-agent.json", agent)
        dump(out/"reply.schema.json", SCHEMAS["reply"])
        if checkpoint:
            print("\n[Human checkpoint: agent]\n" + json.dumps(agent, indent=2))
            if input("Approve generated agent definition? [y/N] ").strip().lower() != "y":
                raise RuntimeError("human checkpoint rejected agent; build stopped")
            dump(out/"checkpoint-agent.json", dict(approved=True))

        stage = "eval generation"
        cases = validate(generate(agent), SCHEMAS["evals"])
        dump(out/"evals.json", cases)
        if checkpoint:
            print(f"\n[Human checkpoint: evaluations] Generated {len(cases)} cases.")
            if input("Approve generated evaluation set? [y/N] ").strip().lower() != "y":
                raise RuntimeError("human checkpoint rejected evaluations; build stopped")
            dump(out/"checkpoint-evals.json", dict(approved=True, cases=len(cases)))

        dev, audit = (
            ([c for c in cases if c["split"] == part])
            for part in ("dev", "audit")
        )

        if not dev or not audit:
            raise ValueError("Both development and audit partitions are required.")

        stage = "optimization"
        rows = score(agent, dev)
        dump(out/"round-0.json", rows)

        history, used = [], set()
        cards = [dict(round=0, passed=count(rows), total=len(rows), selected=True)]
        stop = "maximum three development evaluation rounds"

        for i in (1, 2):
            change = propose(agent, rows, used)

            if not change:
                stop = ("all development cases passed" if count(rows) == len(rows)
                        else "no applicable scoped patch")
                break

            category, path, value, why, ids = change
            candidate = copy.deepcopy(agent)
            target = candidate["retrieval"] if "." in path else candidate
            key = path.split(".")[-1]
            before = target[key]
            target[key] = value

            validate(candidate, DEF)
            revised = score(candidate, dev)
            dump(out/f"round-{i}.json", revised)

            regressions = [
                o["id"] for o, n in zip(rows, revised)
                if o["judgment"]["passed"] and not n["judgment"]["passed"]
            ]

            accept = count(revised) > count(rows) and not regressions

            history.append(dict(
                round=i,
                category=category,
                path=path,
                before=before,
                after=value,
                why=why,
                addressed=ids,
                score_before=count(rows),
                score_after=count(revised),
                total=len(rows),
                accepted=accept,
                regressions=regressions
            ))

            cards.append(dict(
                round=i,
                passed=count(revised),
                total=len(rows),
                selected=accept
            ))

            used.add((path, str(value)))

            if accept:
                agent, rows = candidate, revised

        stage = "sealed audit"
        final = score(agent, audit)

        dump(out/"audit.json", final)
        dump(out/"agent.json", agent)
        dump(out/"iterations.json", history)
        dump(out/"scorecards.json", dict(
            development=cards,
            audit=dict(passed=count(final), total=len(final))
        ))

        failed = [r for r in rows+final if not r["judgment"]["passed"]]

        lines = [
            "# Quality report",
            "",
            f"Execution: **{profile}**. Stop: {stop}.",
            f"Selected development: **{count(rows)}/{len(rows)}**. "
            f"Sealed audit: **{count(final)}/{len(final)}**.",
            "The audit partition was not used for patch selection.",
            "",
            "## Unsupported brief requirements",
            *["- " + g["topic"] + ": " + g["reason"]
              for g in req["coverage"] if g["status"] == "gap"],
            "",
            "## Remaining measured failures",
            *[
                f"- {r['id']} ({r['kind']}): "
                f"{r['judgment']['category']} — {r['judgment']['reason']}"
                for r in failed
            ]
        ]

        if not failed:
            lines.append("None on this finite generated suite. This is not a claim of general accuracy.")

        lines += [
            "",
            "## Interpretation",
            f"- Suite composition: {Counter(c['kind'] for c in cases)}. "
            f"Tools: {agent['tools']}.",
            "The split holds out questions, not documents. Cases share source vocabulary and the "
            "factory's interpretation of the sources. Human-written holdouts and adversarial "
            "paraphrases are necessary to validate answers.",
            "A reference-profile pass is not evidence of local-model quality."
        ]

        lines += ["", "## Model-call budget", f"- {budget_snapshot()}"]
        (out/"report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
        return out

    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        dump(out/"error.json", dict(stage=stage, error=str(exc), shipped=False))
        raise
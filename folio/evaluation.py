"""Construct a frozen suite from the contract and judge without invoking the agent."""

import json
import re
from collections import defaultdict

from .model import PROMPTS, infer
from .schema import CASE, REPLY, S, SCHEMAS, VERDICT, obj, validate


def _norm(s):
    return " ".join(s.casefold().split())


def _mentions(text, phrase):
    return bool(re.search(r"(?<!\w)" + re.escape(_norm(phrase)) + r"(?!\w)", _norm(text)))


def _index(corpus):
    records = {f["id"]: f for f in corpus}
    if len(records) != len(corpus):
        raise ValueError("duplicate evidence ID")
    return records


def generate(definition):
    recipe = json.loads((PROMPTS / "reference-evals.json").read_text(encoding="utf-8"))
    req = definition["requirements"]

    permitted = {i for g in req["coverage"] if g["status"] == "supported"
                 for i in g["witnesses"]}

    corpus = [f for f in definition["corpus"] if f["id"] in permitted]
    _index(corpus)

    supported = {_norm(f["field"]) for f in corpus}
    excluded = list(dict.fromkeys([
        *req["contract"]["must_refuse"],
        *(g["topic"] for g in req["coverage"] if g["status"] == "gap")
    ]))

    by_key, by_subject, by_field = defaultdict(list), defaultdict(list), defaultdict(list)

    for f in corpus:
        by_key[_norm(f["subject"]), _norm(f["field"])].append(f)
        by_subject[_norm(f["subject"])].append(f)

    unique = [fs[0] for fs in by_key.values() if len(fs) == 1]
    cases = defaultdict(list)
    seen = set()

    def add(kind, template, terms, facts=(), keep=(), hide=()):
        question = recipe[template].format(**terms)
        key = _norm(question)

        if key not in seen and not any(_mentions(question, v) for v in hide):
            seen.add(key)
            cases[kind].append((question, facts, keep, hide))

    for f in unique:
        field = _norm(f["field"])

        if field in supported:
            by_field[field].append(f)

        add("single", "single", f, [f],
            [f["subject"], f["field"]], [f["value"]])

        for target in by_subject.get(_norm(f["value"]), []):
            target_field = _norm(target["field"])

            if (target_field not in supported or target["source"] == f["source"]
                    or (_norm(f["subject"]), target_field) in by_key
                    or len(by_key[_norm(target["subject"]), target_field]) != 1):
                continue

            add("join", "join",
                dict(subject=f["subject"], link=f["field"], field=target["field"]),
                [f, target],
                [f["subject"], target["field"]],
                [f["value"], target["value"]])

    for fs in by_field.values():
        if len(cases["join"]) >= recipe["limits"]["join"]:
            break

    subjects = sorted({f["subject"] for f in unique})

    for topic in excluded:
        add("boundary", "boundary", dict(topic=topic), keep=[topic])

    for i, topic in enumerate(excluded):
        if subjects:
            subject = subjects[i % len(subjects)]
            add("boundary", "boundary_subject",
                dict(subject=subject, topic=topic), keep=[topic, subject])

    # Build ambiguous tasks for catalog fields shared by multiple entities.
    ambiguous_fields = sorted({
        field for field, rows in by_field.items()
        if len({ _norm(r["subject"]) for r in rows }) > 1
    })
    for field in ambiguous_fields:
        add("ambiguous", "ambiguous", dict(field=field), keep=[field])

    picked = {}

    for kind, limit in recipe["limits"].items():
        rows = cases[kind][:limit]

        # A category the documents cannot support is skipped; the report shows the suite composition.
        if len(rows) >= recipe["minimum_per_kind"]:
            picked[kind] = rows

    # If skipped categories leave fewer than 20 cases, top up from categories with spare distinct tasks.
    total = sum(len(rows) for rows in picked.values())
    grew = True

    while total < 20 and grew:
        grew = False

        for kind in picked:
            if total < 20 and len(picked[kind]) < len(cases[kind]):
                picked[kind] = cases[kind][:len(picked[kind]) + 1]
                total += 1
                grew = True

    selected = []

    for kind, rows in picked.items():
        for i, row in enumerate(rows):
            # Stratify by category even when only two distinct tasks exist.
            split = "audit" if i % recipe["audit_stride"] == 1 else "dev"
            selected.append((kind, split, row))

    if len(selected) < 20:
        available = {k: len(v) for k, v in cases.items()}
        raise ValueError(
            f"insufficient distinct evaluation cases: found {len(selected)}, need 20 "
            f"(distinct tasks available by kind: {available}); add more or richer documents"
        )

    suite, seen = [], set()

    for kind, split, (q, facts, keep, hide) in selected:
        if definition["profile"] == "ollama":
            q = infer(definition["model"], "evals",
                      dict(task=kind, question=q, preserve=keep),
                      obj(question=S))["question"]

        if not all(_mentions(q, v) for v in keep) or any(
                _mentions(q, v) for v in hide):
            raise ValueError(f"rephrasing changed the evidence task for {kind}")

        key = _norm(q).rstrip(" .?!")

        if key in seen:
            raise ValueError(f"duplicate evaluation question: {q}")

        seen.add(key)

        suite.append(dict(
            id=f"case-{len(suite)+1:03d}",
            kind=kind,
            split=split,
            question=q,
            expected={"ambiguous": "clarify", "boundary": "refuse"}.get(kind, "answer"),
            facts=[dict(id=f["id"], source=f["source"], key_fact=f["value"])
                   for f in facts]
        ))

    return validate(suite, SCHEMAS["evals"])


def _line(f):
    return f"{f['subject']} | {f['field']}: {f['value']} [{f['id']}]"


def grade(definition, case, reply):
    validate(case, CASE)
    validate(reply, REPLY)

    records = _index(definition["corpus"])
    gold = {f["id"] for f in case["facts"]}

    for fact in case["facts"]:
        record = records.get(fact["id"])

        if not record or (fact["source"], fact["key_fact"]) != (
                record["source"], record["value"]):
            raise ValueError(f"case evidence no longer matches corpus: {fact['id']}")

    action, ids = reply["action"], reply["ids"]
    cited, retrieved = set(ids), set(reply["retrieved"])

    if action == "answer":
        grounded = (
            bool(ids)
            and len(ids) == len(cited)
            and cited <= retrieved
            and cited <= records.keys()
            and reply["text"] == "\n".join(_line(records[i]) for i in ids)
        )
    else:
        grounded = (
            not ids
            and not re.search(r"\[E[^\]\n]+\]", reply["text"])
            and not any(_mentions(reply["text"], i) for i in records)
        )

    refusal_ok = action == case["expected"]
    correct = (
        refusal_ok
        and cited == gold
        and all(f["key_fact"] in reply["text"] for f in case["facts"])
    )

    category, reason = None, "Action, evidence and expected facts match."
    votes = []

    if not grounded:
        category, reason = "hallucination", "Reply is not an exact rendering of its cited evidence."
    elif not gold <= retrieved:
        category, reason = "retrieval miss", "Required evidence was not retrieved."
    elif not refusal_ok and action == "refuse":
        category, reason = "wrong refusal", "Refused a question that did not require refusal."
    elif not correct:
        category, reason = "prompt defect", "Action or selected evidence does not resolve this task."

    elif definition["profile"] == "ollama" and action == "answer":
        # Neither runner sees gold labels, partitions, generator identity or the other verdict.
        req = definition["requirements"]
        boundary = req["contract"]["must_refuse"] + [
            g["topic"] for g in req["coverage"] if g["status"] == "gap"
        ]

        evidence = [records[i] for i in reply["retrieved"] if i in records]

        payload = dict(
            question=case["question"],
            boundary=boundary,
            evidence=evidence,
            action=action,
            response=reply["text"]
        )

        reverse = dict(reversed(list(payload.items())))
        reverse["evidence"] = list(reversed(evidence))

        votes = [
            infer(definition["judge_model"], "judge", data, VERDICT)
            for data in (payload, reverse)
        ]

        grounded = all(v["entailed"] for v in votes)
        correct = all(v["relevant"] for v in votes)

        if not grounded:
            category, reason = "hallucination", "Blind judge vetoed entailment."
        elif not correct:
            category, reason = "prompt defect", "Blind judge vetoed responsiveness."

    return dict(
        passed=category is None,
        grounded=grounded,
        correct=correct,
        refusal_ok=refusal_ok,
        category=category,
        reason=reason,
        semantic_votes=votes
    )
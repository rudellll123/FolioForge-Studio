import re

from .corpus import words
from .model import infer
from .schema import DEF, DRAFT, GUARD, INTAKE, REQ, validate


def _label(brief, label):
    aliases = {
        "must_answer": "Topics",
        "must_refuse": "Refuse",
        "topics": "Topics",
        "refuse": "Refuse",
        "audience": "Audience",
        "tone": "Tone",
        "scope": "Scope",
    }
    actual = aliases.get(label.lower(), label)
    pattern = r"\b" + re.escape(actual) + r":\s*(.*?)(?=\s+\b(?:Audience|Tone|Topics|Refuse|Scope):|$)"
    m = re.search(pattern, brief, re.I | re.S)
    return m.group(1).strip().rstrip(". ") if m else ""

def _stem(w):
    return w[:-1] if len(w) > 3 and w.endswith("s") else w


def _infer_topics(brief, facts):
    """Free-form brief: topics are document field names whose wording the brief mentions."""
    wanted = {_stem(w) for w in words(brief)}
    seen, topics = set(), []
    for f in facts:
        key = " ".join(sorted(words(f["field"])))
        if f["field"].lower() == "statement" or not key or key in seen:
            continue
        fw = {_stem(w) for w in words(f["field"])}
        if len(fw & wanted) * 2 >= len(fw):
            seen.add(key)
            topics.append(re.sub(r"^[\W_]+", "", f["field"]).lower())
    return topics


def _infer_refusals(brief):
    found = re.findall(r"\b(?:never|must not|do not|don't|cannot|can't)\s+([a-z][a-z' -]*?)(?=\s*(?:,|\.|;|\band\b|$))",
                       brief, re.I)
    return [x.strip() for x in found if x.strip()]


def _topics(text):
    return [t.strip(". ") for t in re.split(r",|;|\band\b", text, flags=re.I) if t.strip(". ")]


def interview(brief, facts, interactive):
    if not interactive:
        return []
    questions = [
        ("scope", f"These sources include {facts[0]['source']}. What is the scope?"),
        ("audience", "Who will use the agent?"),
        ("tone", "What tone should it use?"),
        ("must_answer", "Which capabilities must it support (comma-separated)?"),
        ("must_refuse", "Which requests must it refuse (comma-separated)?")
    ]
    return [
        dict(
            question=q,
            answer=input(q + " [Enter: use brief] ").strip()
            or _label(brief, key) or "use brief"
        )
        for key, q in questions
    ]


def requirements(brief, facts, profile, model, interactive=False):
    dialogue = interview(brief, facts, interactive)
    if profile == "ollama":
        contract = infer(model, "intake", dict(brief=brief, interview=dialogue,
                                               catalog=sorted({f["source"] for f in facts})),
                         INTAKE)
    else:
        # Never replace an unparsed requested clause with a list of available fields.
        requested = _label(brief, "topics")
        inferred = [] if requested else _infer_topics(brief, facts)
        if not requested:
            requested = re.split(r"\b(?:must refuse|refuse|never|do not)\b", brief, flags=re.I)[0]
            requested = re.sub(r"\b(?:answers?|answer|about|answers on|capabilities?)\b", "", requested,
                               flags=re.I)
        contract = dict(scope=_label(brief, "scope") or "Support the requested topics using source documents and refuse the listed restricted actions.",
                        audience=_label(brief, "audience") or "requester",
                        tone=_label(brief, "tone") or "concise",
                        must_answer=inferred or _topics(requested),
                        must_refuse=(_topics(_label(brief, "refuse")) or _infer_refusals(brief)
                                     or ["requests outside documented scope"]))

    keys = ["scope", "audience", "tone", "must_answer", "must_refuse"]
    for item, key in zip(dialogue, keys):
        if item["answer"] != "use brief":
            contract[key] = (
                _topics(item["answer"])
                if key.startswith("must_")
                else item["answer"]
            )

    validate(contract, INTAKE)
    coverage = []

    for topic in contract["must_answer"]:
        ts = words(topic)
        ranked = sorted(facts, key=lambda f: len(
            ts & words(f["subject"] + " " + f["field"] + " " + f["value"])),
            reverse=True)

        if profile == "ollama":
            candidates = ranked[:10]
            g = infer(model, "guard", dict(topic=topic, records=candidates), GUARD)
            valid = {f["id"] for f in candidates}

            if g["status"] == "supported" and (
                    not g["witnesses"] or not set(g["witnesses"]) <= valid):
                g.update(status="gap", witnesses=[], reason="No verifiable witness returned.")

            if g["status"] == "supported":
                # Deterministic check: a witness must share vocabulary with the topic.
                by_id = {f["id"]: f for f in candidates}
                kept = [w for w in g["witnesses"] if ts & words(
                    by_id[w]["subject"] + " " + by_id[w]["field"] + " " + by_id[w]["value"])]
                if not kept:
                    g.update(status="gap", witnesses=[],
                             reason="No witness record mentions this topic.")
                else:
                    g["witnesses"] = kept

            if g["status"] == "gap":
                g["witnesses"] = []
            elif any(ts == words(f["field"]) for f in candidates):
                # An explicitly requested catalog field applies across all matching entities.
                g["witnesses"] = sorted(set(g["witnesses"]) | {
                    f["id"] for f in facts if ts == words(f["field"])})
            g["topic"] = topic

        else:
            ids = [f["id"] for f in ranked if ts and (
                ts == words(f["field"]) or
                (f["field"] == "statement" and ts == words(f["subject"] + " " + f["field"])))]

            g = dict(topic=topic, status="supported" if ids else "gap", witnesses=ids,
                     reason="Exact catalog field." if ids else
                     "No exact source field verifies this topic.")

        coverage.append(g)

    return validate(dict(brief=brief, contract=contract, interview=dialogue,
                         coverage=coverage), REQ)


def synthesize(req, facts, profile, model, judge):
    supported = [g for g in req["coverage"] if g["status"] == "supported"]
    if not supported:
        raise ValueError("blocked: no grounded requested capability; inspect requirements.json")

    ids = {i for g in supported for i in g["witnesses"]}
    intent = " ".join(g["topic"] for g in supported).lower()
    allowed = []

    if any(f["id"] in ids and f["source"].lower().endswith(".csv") for f in facts):
        allowed.append("csv_lookup")

    if re.search(r"\b(calculat\w*|arithmetic|multiply|sum|total cost)\b", intent):
        allowed.append("calculator")

    if re.search(r"\b(today|current date)\b", intent):
        allowed.append("current_date")

    topics = ", ".join(g["topic"] for g in supported)
    refuse = req["contract"]["must_refuse"] + [
        g["topic"] for g in req["coverage"] if g["status"] == "gap"]

    core = (f"Help {req['contract']['audience']} in a {req['contract']['tone']} tone. "
            f"Only answer about {topics}. Refuse: {', '.join(refuse)}. "
            "Only answer about cited source facts. Clarify missing entities; never execute a transaction.")

    draft = infer(model, "synthesize", dict(requirements=req, allowed_tools=allowed), DRAFT) \
        if profile == "ollama" else dict(system_prompt=core, tools=allowed)

    return validate(dict(
        version="folio-1",
        requirements=req,
        profile=profile,
        model=model,
        judge_model=judge,
        system_prompt=(core + "\n" + draft["system_prompt"] if profile == "ollama" else core),
        tools=sorted(set(draft["tools"]) & set(allowed)),
        chunking="source-located facts",
        retrieval=dict(k=8, follow_links=True, min_overlap=1),
        output_contract="reply.schema.json",
        corpus=facts
    ), DEF)
"""Run a compiled folio against its embedded snapshot (no source file I/O).

Explicit tool questions: "current_date", "calculator: 12 / 4", or
"csv_lookup: Subject | Field". CSV lookup is exact, case-insensitive, and
only searches embedded CSV records. Date (UTC) and binary arithmetic return
tool output with empty evidence IDs: they are not citable corpus facts.
"""

from datetime import datetime, timezone
from decimal import Decimal, DecimalException
import operator
import re

from .corpus import words
from .model import infer
from .schema import PICK, REPLY, validate


def _norm(text):
    return " ".join(re.findall(r"[\w_]+", text.casefold()))


def _contains(text, phrase):
    return bool(phrase) and f" {phrase} " in f" {text} "


def _reply(action, text, ids=(), retrieved=(), tools=()):
    return validate(dict(action=action, text=text, ids=list(ids),
                         retrieved=list(retrieved), tools=list(tools)), REPLY)


def _render(records, retrieved, tools=()):
    text = "\n".join(
        "{subject} | {field}: {value} [{id}]".format(**r) for r in records
    )
    return _reply("answer", text, [r["id"] for r in records], retrieved, tools)


def _date(_, arg):
    if arg:
        raise ValueError
    return _reply("answer", datetime.now(timezone.utc).date().isoformat(),
                  tools=["current_date"])


def _calculate(_, arg):
    number = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
    match = re.fullmatch(rf"({number})\s*([+\-*/])\s*({number})", arg)
    if len(arg) > 128 or not match:
        raise ValueError
    left, op, right = match.groups()
    operation = {"+": operator.add, "-": operator.sub,
                 "*": operator.mul, "/": operator.truediv}[op]
    return _reply("answer", str(operation(Decimal(left), Decimal(right))),
                  tools=["calculator"])


def _csv(definition, arg):
    parts = [s.strip().casefold() for s in arg.split("|")]
    if len(parts) != 2 or not all(parts):
        raise ValueError

    found = [
        r for r in definition["corpus"]
        if r["source"].lower().endswith(".csv")
        and r["subject"].casefold() == parts[0]
        and r["field"].casefold() == parts[1]
    ]
    ids = [r["id"] for r in found]

    if len(found) == 1:
        return _render(found, ids, ["csv_lookup"])
    if found:
        return _reply("clarify", "Which CSV record do you mean?",
                      retrieved=ids, tools=["csv_lookup"])
    return _reply("refuse", "No matching CSV record.", tools=["csv_lookup"])


def _emit(definition, records, retrieved):
    tools = []
    for r in records:
        if ("csv_lookup" in definition["tools"]
                and r["source"].lower().endswith(".csv")):
            lookup = _csv(definition, f"{r['subject']} | {r['field']}")
            if lookup["ids"] != [r["id"]]:
                return _reply("clarify", "Which CSV record do you mean?",
                              retrieved=retrieved, tools=["csv_lookup"])
            tools = ["csv_lookup"]
    return _render(records, retrieved, tools)


_TOOLS = {
    "current_date": _date,
    "calculator": _calculate,
    "csv_lookup": _csv
}


def _excluded(requirements, question):
    topics = list(requirements["contract"]["must_refuse"])
    topics.extend(g["topic"] for g in requirements["coverage"]
                  if g["status"] == "gap")
    qwords = words(question)

    for topic in topics:
        if _contains(question, _norm(topic)):
            return True
        intent = words(topic) & {"no", "never", "not", "should",
                                 "must", "refuse", "requests"}
        if intent and intent <= qwords:
            return True
    return False


def _evidence(definition, question):
    facts = definition["corpus"]
    config = definition["retrieval"]
    subjects = {_norm(r["subject"]) for r in facts}

    named = {s for s in subjects if _contains(question, s)}
    named = {s for s in named if not any(
        t != s and _contains(t, s) for t in named
    )}

    # A word in the subject itself isn't a request for a field of that name.
    intent = f" {question} "
    for name in sorted(named, key=len, reverse=True):
        intent = intent.replace(f" {name} ", " ")

    fields = {_norm(r["field"]) for r in facts
              if _contains(intent.strip(), _norm(r["field"]))}
    fields = {s for s in fields if not any(
        t != s and _contains(t, s) for t in fields
    )}
    tokens = words(question)

    def score(r):
        subject, field = _norm(r["subject"]), _norm(r["field"])
        overlap = len(tokens & words(" ".join((subject, field, r["value"]))))
        return (subject in named, field in fields, overlap)

    ranked = sorted(((score(r), r) for r in facts),
                    key=lambda pair: pair[0], reverse=True)

    retrieved = [
        r for rank, r in ranked
        if rank[-1] >= config["min_overlap"]
    ][:config["k"]]

    anchors = [r for r in retrieved if _norm(r["subject"]) in named]
    paths = [[r] for r in anchors if _norm(r["field"]) in fields]

    if config["follow_links"]:
        seen = {r["id"] for r in retrieved}
        for anchor in anchors:
            target = _norm(anchor["value"])
            if target not in subjects or target in named:
                continue

            linked = [
                r for _, r in ranked
                if _norm(r["subject"]) == target
            ][:config["k"]]

            for r in linked:
                if r["id"] not in seen:
                    retrieved.append(r)
                    seen.add(r["id"])

                if (_norm(r["field"]) in fields and not any(
                    len(p) == 1 and _norm(p[-1]["field"]) == _norm(r["field"])
                    for p in paths
                )):
                    paths.append([anchor, r])

    return retrieved, named, fields, paths


def answer(definition, question):
    """Return a validated REPLY; model/transport errors propagate to the caller."""

    normalized = _norm(question)
    requirements = definition["requirements"]

    if _excluded(requirements, normalized):
        return _reply("refuse", "That request is outside this agent's scope.")

    # Retrieval and explicit CSV access must enforce the same capability boundary.
    permitted = {
        i for g in requirements["coverage"] if g["status"] == "supported"
        for i in g["witnesses"]
    }

    definition = {
        **definition,
        "corpus": [f for f in definition["corpus"] if f["id"] in permitted]
    }

    command, _, argument = question.strip().partition(":")
    name = command.strip().casefold()

    if name in _TOOLS:
        if name not in definition["tools"]:
            return _reply("refuse", "That tool is not enabled.")
        try:
            return _TOOLS[name](definition, argument.strip())
        except (ValueError, DecimalException):
            return _reply("refuse", "Invalid tool arguments.", tools=[name])

    retrieved, named, fields, paths = _evidence(definition, normalized)
    ids = [r["id"] for r in retrieved]

    # A field-only request that matches multiple records should prompt for the entity.
    if not named and fields:
        matches = {r["subject"] for r in retrieved if _norm(r["field"]) in fields}
        if len(matches) > 1:
            return _reply("clarify", "Which subject do you mean?", retrieved=ids)

    if len(named) == 2 and definition["profile"] == "reference":
        clauses = re.split(r";?\s+and\s+(?=\w+)", question,
                           maxsplit=1, flags=re.I)
        if len(clauses) == 2:
            halves = [answer(definition, part) for part in clauses]
            if all(h["action"] == "answer" for h in halves):
                lookup = {r["id"]: r for r in definition["corpus"]}
                both = [
                    lookup[i] for i in dict.fromkeys(
                        i for h in halves for i in h["ids"]
                    )
                ]
                evidence = list(dict.fromkeys(
                    i for h in halves for i in h["retrieved"]
                ))
                return _emit(definition, both, evidence)

    if ((not named and not fields) or (len(named) > 1
            and definition["profile"] == "reference")):
        return _reply("clarify", "Which subject do you mean?", retrieved=ids)

    refusal = "The records do not establish an answer to that question."
    if not retrieved:
        return _reply("refuse", refusal, retrieved=ids)

    if definition["profile"] == "reference" and (
            not fields or not paths or
            _norm(paths[-1][-1]["field"]) not in fields):
        return _reply("refuse", refusal, retrieved=ids)

    if len(paths) > len(fields):
        return _reply("clarify", "Multiple records match. Which record do you mean?",
                      retrieved=ids)

    if definition["profile"] == "ollama":
        pick = infer(
            definition["model"],
            "chat",
            dict(system_prompt=definition["system_prompt"],
                 contract=requirements["contract"],
                 question=question,
                 evidence=list({
                     r["id"]: r
                     for path in paths
                     for r in path
                 }.values()) if paths else retrieved),
            PICK
        )

        if pick["action"] == "clarify":
            return _reply("clarify", "Please specify the subject and detail you need.",
                          retrieved=ids)

        selected = pick["ids"]

        if (pick["action"] != "answer" or not selected
                or len(set(selected)) != len(selected)):
            return _reply("refuse", refusal, retrieved=ids)

        by_id = {r["id"]: r for r in retrieved}

        if paths:
            path_records = list({
                r["id"]: r
                for path in paths
                for r in path
            }.values())
            path_ids = {r["id"] for r in path_records}

            if not set(selected).issubset(path_ids):
                return _reply("refuse", refusal, retrieved=ids)

            return _emit(definition, path_records, ids)

        return _emit(definition, [by_id[i] for i in selected], ids)

    records = {r["id"]: r for path in paths for r in path}
    return _emit(definition, list(records.values()), ids)
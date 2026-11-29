"""JSON Schema subset used both at the inference boundary and on disk."""
from __future__ import annotations

S = {"type": "string", "minLength": 1}
I = {"type": "integer"}
B = {"type": "boolean"}


def arr(items, n=0):
    return {"type": "array", "items": items, "minItems": n}


def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields),
            "additionalProperties": False}


def enum(*values):
    return {"type": "string", "enum": list(values)}


def validate(v, s, path="$"):
    t = s["type"]
    if type(v) is not {"string": str, "integer": int, "object": dict,
                       "array": list, "boolean": bool}[t]:
        raise ValueError(f"{path}: expected {t}")
    if "enum" in s and v not in s["enum"]:
        raise ValueError(f"{path}: invalid choice")
    if t == "string" and len(v.strip()) < s.get("minLength", 0):
        raise ValueError(f"{path}: empty string")
    if t == "integer" and not s.get("minimum", v) <= v <= s.get("maximum", v):
        raise ValueError(f"{path}: outside allowed bounds")
    if t == "object":
        if set(v) != set(s["properties"]):
            raise ValueError(f"{path}: expected fields {list(s['properties'])}")
        for k, child in s["properties"].items():
            validate(v[k], child, path + "." + k)
    if t == "array":
        if len(v) < s.get("minItems", 0) or len(v) > s.get("maxItems", len(v)):
            raise ValueError(f"{path}: invalid array size")
        for i, item in enumerate(v):
            validate(item, s["items"], f"{path}[{i}]")
    return v


FACT = obj(id=S, source=S, locator=S, subject=S, field=S, value=S, quote=S)

INTAKE = obj(scope=S, audience=S, tone=S, must_answer=arr(S, 1),
             must_refuse=arr(S, 1))

GUARD = obj(topic=S, status=enum("supported", "gap"), witnesses=arr(S), reason=S)

REQ = obj(brief=S, contract=INTAKE,
          interview={**arr(obj(question=S, answer=S)), "maxItems": 5},
          coverage=arr(GUARD, 1))

ACTION = enum("answer", "clarify", "refuse")

PICK = obj(action=ACTION, ids=arr(S))

TOOL = enum("csv_lookup", "calculator", "current_date")

REPLY = obj(action=ACTION, text=S, ids=arr(S), retrieved=arr(S), tools=arr(TOOL))

KIND = enum("single", "join", "ambiguous", "boundary")

CASE = obj(id=S, kind=KIND, question=S, expected=ACTION,
           facts=arr(obj(id=S, source=S, key_fact=S)),
           split=enum("dev", "audit"))

DRAFT = obj(system_prompt=S, tools=arr(TOOL))

DEF = obj(version=enum("folio-1"), system_prompt=S, requirements=REQ,
          profile=enum("reference", "ollama"), model=S, judge_model=S,
          tools=arr(TOOL),
          chunking=enum("source-located facts"), retrieval=obj(
              k={**I, "minimum": 1, "maximum": 12}, follow_links=B,
              min_overlap={**I, "minimum": 1, "maximum": 4}),
          output_contract=enum("reply.schema.json"), corpus=arr(FACT, 1))

VERDICT = obj(entailed=B, relevant=B)

SCHEMAS = {"requirements": REQ, "agent": DEF, "evals": arr(CASE, 20),
           "reply": REPLY}
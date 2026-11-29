import argparse
import json
import sys
from pathlib import Path

from .factory import build, dump
from .evaluation_tools import regression, tournament
from .runner import answer
from .schema import DEF, SCHEMAS, validate


def main():
    cli = argparse.ArgumentParser(prog="python -m folio")
    subs = cli.add_subparsers(dest="cmd", required=True)

    b = subs.add_parser("build", help="compile and evaluate in a NEW output directory")
    b.add_argument("--brief", type=Path, required=True)
    b.add_argument("--docs", type=Path, required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--profile", choices=["reference", "ollama"], default="reference")
    b.add_argument("--model", default="qwen2.5:3b")
    b.add_argument("--judge-model", default="gemma3:4b")
    b.add_argument("--interactive", "--interview", dest="interactive", action="store_true",
                   help="ask up to five intake questions (alias: --interview)")
    b.add_argument("--max-model-calls", type=int, default=100,
                   help="Ollama inference-call budget per build (default: 100)")
    b.add_argument("--max-seconds", type=int, default=600,
                   help="elapsed inference budget in seconds per build (default: 600)")
    b.add_argument("--max-estimated-tokens", type=int, default=120000,
                   help="Ollama estimated input-token budget per build (default: 120000)")
    b.add_argument("--checkpoint", action="store_true",
                   help="require human approval of requirements, agent and evaluations")

    c = subs.add_parser("chat")
    c.add_argument("--agent", type=Path)
    c.add_argument("--question", nargs="?")
    c.add_argument("--json", action="store_true")

    r = subs.add_parser("regression", help="compare two agent definitions on a supplied evaluation set")
    r.add_argument("--baseline", type=Path, required=True)
    r.add_argument("--candidate", type=Path, required=True)
    r.add_argument("--evals", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)

    t = subs.add_parser("tournament", help="rank Ollama prompt variants on development cases only")
    t.add_argument("--agent", type=Path, required=True)
    t.add_argument("--evals", type=Path, required=True)
    t.add_argument("--variants", type=Path, required=True)
    t.add_argument("--out", type=Path, required=True)

    s = subs.add_parser("schemas")
    s.add_argument("directory", type=Path)

    args = cli.parse_args()

    if args.cmd == "build":
        print(build(args.brief.read_text(encoding="utf-8"), args.docs, args.out,
                    args.profile, args.model, args.judge_model, args.interactive, args.checkpoint,
                    args.max_model_calls, args.max_estimated_tokens, args.max_seconds))

    elif args.cmd == "regression":
        print(json.dumps(regression(args.baseline, args.candidate, args.evals, args.out), indent=2))

    elif args.cmd == "tournament":
        print(json.dumps(tournament(args.agent, args.evals, args.variants, args.out), indent=2))

    elif args.cmd == "schemas":
        args.directory.mkdir(exist_ok=True, parents=True)
        for name, schema in SCHEMAS.items():
            dump(args.directory / (name + ".schema.json"), schema)

    else:
        agent = validate(json.loads(args.agent.read_text(encoding="utf-8")), DEF)
        while True:
            try:
                q = args.question if args.question is not None else input("> ")
            except EOFError:
                break
            if q.strip().lower() in {"q", "quit"}:
                break
            result = answer(agent, q)
            print(json.dumps(result, indent=2) if args.json else result["text"])
            if args.question is not None:
                break


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as e:
        sys.exit(f"FolioForge: {e}")
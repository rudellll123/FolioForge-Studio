import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from folio.compiler import requirements, synthesize
from folio.corpus import ingest
from folio.evaluation import generate, grade
from folio.factory import build, count
from folio.model import infer
from folio.runner import answer
from folio.schema import CASE, DEF, PICK, REPLY, validate

ROOT = Path(__file__).resolve().parents[1]


def definition(demo):
    folder = ROOT / "demos" / demo
    facts, _ = ingest(folder / "docs")
    r = requirements((folder / "brief.txt").read_text(), facts, "reference", "-")
    return synthesize(r, facts, "reference", "-", "-")


class EvidenceFactoryTests(unittest.TestCase):

    def test_least_privilege_and_block(self):
        a = definition("film")
        self.assertEqual([], a["tools"])
        self.assertEqual(["csv_lookup"], definition("loom")["tools"])
        req = requirements("Topics: width percentile, unknown toll.", a["corpus"],
                           "reference", "-")
        with self.assertRaisesRegex(ValueError, "blocked"):
            synthesize(req, a["corpus"], "reference", "-", "-")

    def test_no_eval_dependency_or_fabricated_citation(self):
        a = definition("film")
        a["retrieval"]["follow_links"] = True
        reply = validate(answer(a, "What is the screening limit for Glass Tram?"), REPLY)
        self.assertIn("one matinee", reply["text"])
        sources = {f["source"] for f in a["corpus"] if f["id"] in reply["ids"]}
        self.assertEqual(2, len(sources))
        self.assertNotEqual("answer", answer(a, "What's the insurance premium for Glass Tram?")["action"])

    def test_scope_applies_to_direct_csv_and_chat(self):
        a = definition("loom")
        a["requirements"]["coverage"] = [
            g for g in a["requirements"]["coverage"]
            if g["topic"] == "shaft count"
        ]
        for query in ("csv_lookup: Heron Frame | weaving width",
                      "What is Heron Frame's weaving width?"):
            self.assertEqual("refuse", answer(a, query)["action"])

    def test_generation_and_judge_rejects_padding(self):
        a = definition("loom")
        cases = generate(a)
        self.assertGreaterEqual(len(cases), 20)
        self.assertEqual(4, len({c["kind"] for c in cases}))
        case = next(c for c in cases if c["kind"] == "single")
        validate(case, CASE)
        ref = case["facts"][0]
        f = next(f for f in a["corpus"] if f["id"] == ref["id"])
        ans = dict(action="answer",
                   text=f"{f['subject']} | {f['field']}: {f['value']} [{f['id']}]",
                   ids=[f["id"]], retrieved=[f["id"]], tools=[])
        self.assertTrue(grade(a, case, ans)["passed"])
        ans["text"] += "\nThis item is always available."
        self.assertFalse(grade(a, case, ans)["passed"])

    def test_ollama_boundary_repair(self):
        from io import BytesIO
        responses = [
            BytesIO(json.dumps({"message": {"content": x}}).encode())
            for x in [
                '{"unexpected":4}',
                '{"action":"refuse","ids":[]}'
            ]
        ]
        with patch("urllib.request.urlopen", side_effect=responses) as post:
            self.assertEqual("refuse", infer("mock", "chat", {}, PICK)["action"])
            self.assertEqual(2, post.call_count)


    def test_human_checkpoints_are_recorded(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            folder = ROOT / "demos" / "loom"
            out = Path(tmp) / "approved"
            brief = (folder / "brief.txt").read_text(encoding="utf-8")
            with patch("builtins.input", return_value="y"):
                build(brief, folder / "docs", out, checkpoint=True)
            for name in ("checkpoint-requirements.json", "checkpoint-agent.json", "checkpoint-evals.json"):
                self.assertTrue((out / name).is_file(), name)


    def test_model_budget_blocks_over_limit(self):
        from io import BytesIO
        from folio.model import configure_budget
        configure_budget(max_calls=1, max_tokens=10000)
        mock_response = BytesIO(json.dumps({"message": {"content": '{\"action\":\"refuse\",\"ids\":[]}'}}).encode())
        with patch("urllib.request.urlopen", return_value=mock_response):
            infer("mock", "chat", {}, PICK)
        with patch("urllib.request.urlopen") as post:
            with self.assertRaisesRegex(RuntimeError, "model-call budget"):
                infer("mock", "chat", {}, PICK)
            post.assert_not_called()
        configure_budget()


    def test_regression_report_compares_cases(self):
        from folio.evaluation_tools import regression
        with tempfile.TemporaryDirectory() as tmp:
            a = definition("film")
            suite = generate(a)
            baseline = Path(tmp) / "baseline.json"
            candidate = Path(tmp) / "candidate.json"
            evals = Path(tmp) / "evals.json"
            out = Path(tmp) / "regression.json"
            for path in (baseline, candidate):
                path.write_text(json.dumps(a), encoding="utf-8")
            evals.write_text(json.dumps(suite), encoding="utf-8")
            report = regression(baseline, candidate, evals, out)
            self.assertEqual(report["total"], len(suite))
            self.assertEqual([], report["regressions"])
            self.assertTrue(out.is_file())


    def test_labeled_brief_parsing_does_not_bleed_labels(self):
        from folio.compiler import _label, _topics
        brief = "Audience: members. Tone: clear. Topics: plan, fee. Refuse: refunds, deposits."
        self.assertEqual("members", _label(brief, "audience"))
        self.assertEqual("clear", _label(brief, "tone"))
        self.assertEqual(["plan", "fee"], _topics(_label(brief, "topics")))
        self.assertEqual(["refunds", "deposits"], _topics(_label(brief, "refuse")))


    def test_unseen_manual_review_suite(self):
        from folio.factory import score
        folder = ROOT / "demos" / "unseen"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "unseen-build"
            build((folder / "brief.txt").read_text(encoding="utf-8"), folder / "docs", out)
            agent = validate(json.loads((out / "agent.json").read_text(encoding="utf-8")), DEF)
            cases = json.loads((folder / "manual-evals.json").read_text(encoding="utf-8"))
            rows = score(agent, cases)
            self.assertEqual(6, count(rows))
            self.assertEqual(6, len(rows))

    def test_unseen_collection_full_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "source"
            d.mkdir()

            (d/"units.csv").write_text(
                "unit,plan code,port,finish\n"
                "Axle,Delta Plan,east,matte\n"
                "Bolt,Amber Plan,west,satin\n"
                "Cog,Azure Plan,north,gloss\n"
            )

            (d/"plans.md").write_text(
                "# Delta Plan\nTerm: 2 days\nFee: 5 coins\nDesk: Red hall\n"
                "# Amber Plan\nTerm: 3 days\nFee: 6 coins\nDesk: Blue hall\n"
                "# Azure Plan\nTerm: 4 days\nFee: 7 coins\nDesk: Grey hall\n"
            )

            o = Path(tmp) / "result"
            brief = "Topics: plan code, port, finish, term, fee, desk, delivery time. Refuse: issue refunds, take deposits."

            build(brief, d, o)

            agent = validate(json.loads((o/"agent.json").read_text()), DEF)
            q = answer(agent, "What is the fee for Axle?")
            self.assertIn("5 coins", q["text"])
            self.assertTrue((o/"report.md").is_file())

            cases = json.loads((o/"evals.json").read_text())
            dev = {c["id"] for c in cases if c["split"] == "dev"}

            for f in o.glob("round-*.json"):
                self.assertEqual(
                    {r["id"] for r in json.loads(f.read_text())},
                    dev
                )

            self.assertLessEqual(len(list(o.glob("round-*.json"))), 3)


if __name__ == "__main__":
    unittest.main()
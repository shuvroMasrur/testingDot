import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

from decision_demo import MODEL, SAMPLE, main, recommendation, suggest


class DecisionDemoTests(unittest.TestCase):
    def test_live_request_shape_and_result(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(
            answers={"queue": SimpleNamespace(choice="support", confidence=0.92)}
        )
        self.assertEqual(suggest(client, SAMPLE)["suggested_queue"], "support")
        request = client.decisions.create.call_args.kwargs
        self.assertEqual(request["model"], MODEL)
        self.assertEqual(request["input"], SAMPLE)
        self.assertEqual(request["questions"]["queue"]["type"], "choice")
        self.assertIn("manual_review", request["questions"]["queue"]["criteria"])

    def test_inconclusive_or_invalid_results_go_to_review(self):
        for choice, confidence in (
            ("support", 0.79), ("unknown", 0.95), ("support", float("nan")),
            ("support", True), ("support", 1.1), ("support", None),
        ):
            with self.subTest(choice=choice, confidence=confidence):
                self.assertEqual(recommendation(choice, confidence)["suggested_queue"], "manual_review")

    def test_missing_answer_goes_to_review(self):
        client = Mock()
        client.decisions.create.return_value = SimpleNamespace(answers={})
        self.assertEqual(suggest(client, SAMPLE)["suggested_queue"], "manual_review")

    def test_demo_labels_fixture(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["--demo"]), 0)
        self.assertEqual(json.loads(out.getvalue())["mode"], "offline_fixture")

    def test_live_requires_key(self):
        with patch.dict("os.environ", {}, clear=True), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["--live"]), 2)
        self.assertIn("GEMINI_API_KEY", err.getvalue())


if __name__ == "__main__":
    unittest.main()

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

import numpy as np

from app.rag import RagEngine
from scripts.evaluate_rag import (
    _metric_means,
    load_response_rows,
    load_testset,
    score_with_ragas,
    summarize_abstentions,
)


ROOT_DIR = Path(__file__).resolve().parents[1]


class FakeEmbedder:
    def encode(self, texts: list[str], *, normalize_embeddings: bool) -> np.ndarray:
        if not normalize_embeddings:
            raise AssertionError("Expected normalized embeddings")
        return np.array([[1.0, 0.0] for _ in texts])


class FakeCollection:
    def __init__(self, distance: float = 0.1) -> None:
        self.distance = distance

    def query(self, **kwargs: object) -> dict[str, list[list[object]]]:
        if "query_embeddings" not in kwargs:
            raise AssertionError("Expected query embeddings")
        return {
            "documents": [["The rule allows the declared procedure."]],
            "metadatas": [[
                {
                    "title": "Test document",
                    "article": "Article 12",
                    "section": "",
                    "page_start": 3,
                    "date": "",
                }
            ]],
            "distances": [[self.distance]],
        }


class RagEvaluationTests(unittest.TestCase):
    def test_saved_testset_loads_with_expected_case_counts(self) -> None:
        records = load_testset(ROOT_DIR / "data/evaluation/ragas_testset.jsonl")

        self.assertEqual(len(records), 60)
        self.assertEqual(
            sum(record["metadata"]["should_abstain"] for record in records),
            10,
        )

    def test_saved_responses_load_for_scoring(self) -> None:
        row = {
            "user_input": "What is the rule?",
            "response": "The rule applies.",
            "reference": "It applies.",
            "retrieved_contexts": ["The rule applies."],
            "reference_contexts": ["The rule applies."],
            "grounded": True,
            "should_abstain": False,
            "metadata": {"source_document": "data_1.pdf"},
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "responses.jsonl"
            path.write_text(json.dumps(row) + "\n", encoding="utf-8")

            rows = load_response_rows(path)

        self.assertEqual(rows, [row])

    def test_answer_with_context_returns_exact_prompt_context(self) -> None:
        engine = RagEngine(FakeEmbedder(), FakeCollection())  # type: ignore[arg-type]
        with patch("app.rag.call_llm", return_value="The procedure is allowed [1]."):
            response, contexts = engine.answer_with_context("What is allowed?", [])

        self.assertEqual(response.answer, "The procedure is allowed [1].")
        self.assertEqual(len(contexts), 1)
        self.assertIn("Test document - Article 12, page 3", contexts[0])
        self.assertIn("The rule allows the declared procedure.", contexts[0])

    def test_existing_answer_method_still_returns_chat_response(self) -> None:
        engine = RagEngine(FakeEmbedder(), FakeCollection())  # type: ignore[arg-type]
        with patch("app.rag.call_llm", return_value="The procedure is allowed [1]."):
            response = engine.answer("What is allowed?", [])

        self.assertEqual(response.answer, "The procedure is allowed [1].")
        self.assertTrue(response.grounded)

    def test_below_threshold_answer_returns_no_context(self) -> None:
        engine = RagEngine(FakeEmbedder(), FakeCollection(distance=0.99))  # type: ignore[arg-type]
        response, contexts = engine.answer_with_context("Unrelated question", [])

        self.assertFalse(response.grounded)
        self.assertEqual(contexts, [])

    def test_abstention_summary_uses_grounded_flag(self) -> None:
        rows = [
            {"should_abstain": True, "grounded": False},
            {"should_abstain": True, "grounded": True},
            {"should_abstain": False, "grounded": False},
            {"should_abstain": False, "grounded": True},
        ]

        summary = summarize_abstentions(rows)

        self.assertEqual(summary["accuracy"], 0.5)
        self.assertEqual(summary["precision"], 0.5)
        self.assertEqual(summary["recall"], 0.5)
        self.assertEqual(summary["f1"], 0.5)

    def test_metric_means_matches_ragas_parameterized_column_names(self) -> None:
        class FakeSeries:
            def dropna(self) -> list[float]:
                return [0.6, 0.8]

        class FakeDataFrame:
            columns = ["factual_correctness(mode=f1)"]

            def __getitem__(self, column: str) -> FakeSeries:
                if column not in self.columns:
                    raise KeyError(column)
                return FakeSeries()

        means = _metric_means(
            FakeDataFrame(),
            ["factual_correctness"],
        )

        self.assertAlmostEqual(means["factual_correctness"] or 0.0, 0.7)

    def test_ragas_llm_wrapper_accepts_run_config(self) -> None:
        if importlib.util.find_spec("ragas") is None:
            self.skipTest("RAGAS evaluation dependencies are not installed")
        import ragas
        from ragas.run_config import RunConfig

        def initialize_metrics(
            *,
            dataset: Any,
            metrics: list[Any],
            llm: Any,
            run_config: RunConfig,
            raise_exceptions: bool,
        ) -> object:
            self.assertEqual(len(dataset.samples), 1)
            self.assertTrue(raise_exceptions)
            self.assertEqual(
                llm.langchain_llm.rate_limiter.requests_per_second,
                0.25,
            )
            for metric in metrics:
                metric.llm = llm
                metric.init(run_config)
            return object()

        row = {
            "user_input": "What is the rule?",
            "response": "The rule applies.",
            "reference": "It applies.",
            "retrieved_contexts": ["The rule applies."],
            "reference_contexts": ["The rule applies."],
            "should_abstain": False,
        }
        with (
            patch("scripts.evaluate_rag.settings.llm_api_key", "test-key"),
            patch.object(ragas, "evaluate", side_effect=initialize_metrics),
        ):
            result, metric_names = score_with_ragas([row])

        self.assertIsNotNone(result)
        self.assertEqual(len(metric_names), 4)


if __name__ == "__main__":
    unittest.main()

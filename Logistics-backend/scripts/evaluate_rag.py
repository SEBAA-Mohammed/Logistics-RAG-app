"""Run the RAGAS evaluation set against the local RAG pipeline."""

import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import settings  # noqa: E402
from app.rag import RagEngine  # noqa: E402

DEFAULT_DATASET = ROOT_DIR / "data" / "evaluation" / "ragas_testset.jsonl"
DEFAULT_OUTPUT_DIR = ROOT_DIR / "data" / "evaluation" / "results"


def load_testset(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    """Load and validate JSONL test cases."""
    if limit is not None and limit < 1:
        raise ValueError("--limit must be at least 1")

    records: list[dict[str, Any]] = []
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc

            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number}: each row must be a JSON object")
            for field in ("user_input", "reference", "reference_contexts", "metadata"):
                if field not in record:
                    raise ValueError(f"{path}:{line_number}: missing field {field!r}")
            if not isinstance(record["user_input"], str) or not record["user_input"].strip():
                raise ValueError(f"{path}:{line_number}: user_input must be a non-empty string")
            if not isinstance(record["reference"], str) or not record["reference"].strip():
                raise ValueError(f"{path}:{line_number}: reference must be a non-empty string")
            if not isinstance(record["reference_contexts"], list):
                raise ValueError(f"{path}:{line_number}: reference_contexts must be a list")
            metadata = record["metadata"]
            if not isinstance(metadata, dict) or not isinstance(
                metadata.get("should_abstain"), bool
            ):
                raise ValueError(
                    f"{path}:{line_number}: metadata.should_abstain must be a boolean"
                )
            records.append(record)
            if limit is not None and len(records) >= limit:
                break

    if not records:
        raise ValueError(f"No test cases found in {path}")
    return records


def load_response_rows(path: Path, limit: int | None = None) -> list[dict[str, Any]]:
    """Load and validate responses saved by this evaluator."""
    if limit is not None and limit < 1:
        raise ValueError("--limit must be at least 1")

    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc

            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: each row must be a JSON object")
            for field in ("user_input", "response", "reference"):
                if not isinstance(row.get(field), str):
                    raise ValueError(f"{path}:{line_number}: {field} must be a string")
            for field in ("retrieved_contexts", "reference_contexts"):
                contexts = row.get(field)
                if not isinstance(contexts, list) or not all(
                    isinstance(context, str) for context in contexts
                ):
                    raise ValueError(
                        f"{path}:{line_number}: {field} must be a list of strings"
                    )
            for field in ("grounded", "should_abstain"):
                if not isinstance(row.get(field), bool):
                    raise ValueError(f"{path}:{line_number}: {field} must be a boolean")
            if not isinstance(row.get("metadata"), dict):
                raise ValueError(f"{path}:{line_number}: metadata must be an object")

            rows.append(row)
            if limit is not None and len(rows) >= limit:
                break

    if not rows:
        raise ValueError(f"No saved responses found in {path}")
    return rows


def summarize_abstentions(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare the app's grounded flag with each case's expected abstention label."""
    true_positive = sum(
        row["should_abstain"] and not row["grounded"] for row in rows
    )
    false_positive = sum(
        not row["should_abstain"] and not row["grounded"] for row in rows
    )
    false_negative = sum(
        row["should_abstain"] and row["grounded"] for row in rows
    )
    true_negative = sum(
        not row["should_abstain"] and row["grounded"] for row in rows
    )
    total = len(rows)
    precision_denominator = true_positive + false_positive
    recall_denominator = true_positive + false_negative
    precision = true_positive / precision_denominator if precision_denominator else 0.0
    recall = true_positive / recall_denominator if recall_denominator else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "samples": total,
        "accuracy": (true_positive + true_negative) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "true_negative": true_negative,
    }


def collect_responses(
    engine: RagEngine,
    test_cases: list[dict[str, Any]],
    output_path: Path,
) -> list[dict[str, Any]]:
    """Run the test questions through the production RAG answer path."""
    rows: list[dict[str, Any]] = []
    with output_path.open("w", encoding="utf-8", newline="\n") as output_file:
        for index, case in enumerate(test_cases, start=1):
            response, retrieved_contexts = engine.answer_with_context(
                case["user_input"], []
            )
            row = {
                "case_id": index,
                "user_input": case["user_input"],
                "response": response.answer,
                "reference": case["reference"],
                "retrieved_contexts": retrieved_contexts,
                "reference_contexts": case["reference_contexts"],
                "grounded": response.grounded,
                "should_abstain": case["metadata"]["should_abstain"],
                "metadata": case["metadata"],
            }
            rows.append(row)
            output_file.write(json.dumps(row, ensure_ascii=False) + "\n")
            output_file.flush()
            print(f"Collected {index}/{len(test_cases)}")
    return rows


def score_with_ragas(
    rows: list[dict[str, Any]],
) -> tuple[Any, list[str]]:
    """Score answerable cases with RAGAS using the configured LiteLLM model."""
    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not configured in .env")

    from langchain_community.chat_models.litellm import ChatLiteLLM
    from langchain_core.rate_limiters import InMemoryRateLimiter
    import nest_asyncio

    # RAGAS 0.3.3 patches asyncio at import; this breaks task detection on Python 3.14.
    original_nest_apply = nest_asyncio.apply
    nest_asyncio.apply = lambda: None
    try:
        from ragas import EvaluationDataset, evaluate
        from ragas.llms import LangchainLLMWrapper
        from ragas.metrics import (
            Faithfulness,
            FactualCorrectness,
            LLMContextPrecisionWithReference,
            LLMContextRecall,
        )
        from ragas.run_config import RunConfig
    finally:
        nest_asyncio.apply = original_nest_apply

    ragas_rows = [
        {
            "user_input": row["user_input"],
            "response": row["response"],
            "reference": row["reference"],
            "retrieved_contexts": row["retrieved_contexts"],
            "reference_contexts": row["reference_contexts"],
        }
        for row in rows
        if not row["should_abstain"]
    ]
    if not ragas_rows:
        raise ValueError("No answerable cases are available for RAGAS scoring")

    evaluator_llm = LangchainLLMWrapper(
        ChatLiteLLM(
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            model_kwargs={"drop_params": True},
            rate_limiter=InMemoryRateLimiter(
                requests_per_second=0.25,
                check_every_n_seconds=0.1,
                max_bucket_size=1,
            ),
        )
    )
    metrics = [
        Faithfulness(),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
        FactualCorrectness(),
    ]
    result = evaluate(
        dataset=EvaluationDataset.from_list(ragas_rows),
        metrics=metrics,
        llm=evaluator_llm,
        run_config=RunConfig(
            max_workers=3,
            max_retries=2,
            max_wait=10,
        ),
        raise_exceptions=True,
    )
    return result, [metric.name for metric in metrics]


def _metric_means(dataframe: Any, metric_names: list[str]) -> dict[str, float | None]:
    means: dict[str, float | None] = {}
    for metric_name in metric_names:
        column_name = next(
            (
                column
                for column in dataframe.columns
                if column == metric_name or column.startswith(f"{metric_name}(")
            ),
            None,
        )
        if column_name is None:
            means[metric_name] = None
            continue
        values = [float(value) for value in dataframe[column_name].dropna()]
        mean = statistics.mean(values) if values else math.nan
        means[metric_name] = mean if math.isfinite(mean) else None
    return means


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate the local RAG pipeline with the saved RAGAS test set."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET,
        help="JSONL test set path (ignored when --score-responses is used).",
    )
    parser.add_argument(
        "--score-responses",
        type=Path,
        help="Score an existing response JSONL without rerunning retrieval or generation.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for timestamped response, score, and summary files.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Evaluate only the first N rows; useful for a low-cost trial run.",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate and summarize the selected input without calling any models.",
    )
    args = parser.parse_args()

    dataset_path: Path | None = None
    if args.score_responses:
        responses_path = (
            args.score_responses
            if args.score_responses.is_absolute()
            else ROOT_DIR / args.score_responses
        )
        rows = load_response_rows(responses_path, args.limit)
        input_name = f"saved responses from {responses_path}"
        case_count = len(rows)
        answerable_count = sum(not row["should_abstain"] for row in rows)
        abstention_count = case_count - answerable_count
        source_counts = Counter(
            row["metadata"].get("source_document") or "unanswerable"
            for row in rows
        )
    else:
        dataset_path = (
            args.dataset if args.dataset.is_absolute() else ROOT_DIR / args.dataset
        )
        test_cases = load_testset(dataset_path, args.limit)
        input_name = f"cases from {dataset_path}"
        case_count = len(test_cases)
        answerable_count = sum(
            not case["metadata"]["should_abstain"] for case in test_cases
        )
        abstention_count = case_count - answerable_count
        source_counts = Counter(
            case["metadata"].get("source_document") or "unanswerable"
            for case in test_cases
        )

        rows = []
    print(
        f"Loaded {case_count} "
        f"{'saved responses' if args.score_responses else 'cases'}: "
        f"{answerable_count} answerable, {abstention_count} expected abstentions."
    )
    print(f"Input: {input_name}")
    print(f"Source distribution: {dict(source_counts)}")
    if args.validate_only:
        return

    if not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is not configured in .env")

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = args.output_dir
    if not output_dir.is_absolute():
        output_dir = ROOT_DIR / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    scores_path = output_dir / f"ragas_scores_{run_id}.csv"
    summary_path = output_dir / f"ragas_summary_{run_id}.json"

    if not args.score_responses:
        responses_path = output_dir / f"ragas_responses_{run_id}.jsonl"
        engine = RagEngine.from_settings()
        rows = collect_responses(engine, test_cases, responses_path)
    result, metric_names = score_with_ragas(rows)
    scores = result.to_pandas()
    scores.to_csv(scores_path, index=False)

    summary = {
        "run_id": run_id,
        "llm_model": settings.llm_model,
        "dataset": str(dataset_path) if dataset_path else None,
        "samples": len(rows),
        "ragas_scored_samples": sum(not row["should_abstain"] for row in rows),
        "metrics": _metric_means(scores, metric_names),
        "abstention": summarize_abstentions(rows),
        "responses_file": str(responses_path),
        "scores_file": str(scores_path),
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"RAGAS metric means: {summary['metrics']}")
    print(f"Abstention metrics: {summary['abstention']}")
    print(f"Saved response details to {responses_path}")
    print(f"Saved per-sample RAGAS scores to {scores_path}")
    print(f"Saved summary to {summary_path}")


if __name__ == "__main__":
    main()

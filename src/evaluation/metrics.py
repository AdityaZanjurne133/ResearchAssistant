def calculate_citation_metrics(sentence_evaluations: list[dict]) -> dict:
    """
    Calculate sentence-level citation-support metrics.

    Expected input:
        A list of sentence evaluation dictionaries containing
        a `sentence_verdict` field.

    Supported verdicts:
        - supported
        - partially_supported
        - unsupported
        - not_evaluated
    """

    verdicts = [
        "supported",
        "partially_supported",
        "unsupported",
        "not_evaluated"
    ]

    counts = {verdict: 0 for verdict in verdicts}

    for evaluation in sentence_evaluations:
        verdict = evaluation.get("sentence_verdict", "not_evaluated")

        if verdict not in counts:
            raise ValueError(f"Unexpected sentence verdict: {verdict}")

        counts[verdict] += 1

    total = len(sentence_evaluations)

    evaluated = (
        counts["supported"]
        + counts["partially_supported"]
        + counts["unsupported"]
    )

    def calculate_rate(numerator, denominator):
        return round(numerator / denominator, 4) if denominator else 0.0

    metrics = {
        "total_sentences": total,
        "evaluated_sentences": evaluated,
        "not_evaluated_sentences": counts["not_evaluated"],

        "fully_supported_sentences": counts["supported"],
        "partially_supported_sentences": counts["partially_supported"],
        "unsupported_sentences": counts["unsupported"],

        "evaluation_coverage": calculate_rate(evaluated, total),

        "fully_supported_rate": calculate_rate(
            counts["supported"], evaluated
        ),
        "partially_supported_rate": calculate_rate(
            counts["partially_supported"], evaluated
        ),
        "unsupported_rate": calculate_rate(
            counts["unsupported"], evaluated
        )
    }

    return metrics
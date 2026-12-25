from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class EvaluationCriterion(BaseModel):
    """Evaluation result for an individual article criterion."""

    score: int = Field(
        ge=1,
        le=5,
        description="Score assigned on a scale of 1 to 5."
    )

    justification: str = Field(
        description="Explanation supporting the assigned score."
    )


class ArticleEvaluation(BaseModel):
    """Structured evaluation of an article using STORM criteria."""

    model_config = ConfigDict(extra="forbid")

    interest_level: EvaluationCriterion = Field(
        description="Evaluation of the article's interest level."
    )

    coherence_and_organization: EvaluationCriterion = Field(
        description="Evaluation of the article's coherence and organization."
    )

    relevance_and_focus: EvaluationCriterion = Field(
        description="Evaluation of the article's relevance and focus."
    )

    broad_coverage: EvaluationCriterion = Field(
        description="Evaluation of the article's breadth and coverage."
    )

class SupportingEvidence(BaseModel):
    evidence_id: str = Field(
        description="The ID of the evidence block containing this quote."
    )
    quote: str = Field(
        description="An exact quotation from that evidence block."
    )

class CitationAssessment(BaseModel):
    verdict: Literal[
        "supported",
        "partially_supported",
        "unsupported",
        "irrelevant"
    ] = Field(
        description="How well the provided source evidence supports the claim."
    )

    reasoning: str = Field(
        description=(
            "Explain why the evidence supports, partially supports, "
            "does not support, or is irrelevant to the claim."
        )
    )

    supporting_quotes: list[SupportingEvidence] = Field(
        default_factory=list,
        description=(
            "Exact excerpts from the provided evidence that support "
            "the claim. Return an empty list if no supporting evidence exists."
        )
    )

    unsupported_aspects: list[str] = Field(
        default_factory=list,
        description=(
            "Specific parts of the claim that are not established by "
            "the evidence. Return an empty list if all aspects are supported."
        )
    )
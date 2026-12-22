from pydantic import BaseModel, Field, ConfigDict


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
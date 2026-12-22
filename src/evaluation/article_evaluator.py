from langchain_core.messages import SystemMessage, HumanMessage

from src.config import llm_google
from src.schemas.evaluation import ArticleEvaluation
from src.prompts.evaluation.article_evaluation import (
    article_evaluation_instructions
)
from src.evaluation.text_processing import (
    count_words,
    trim_article
)


def evaluate_article(
    article: str,
    max_words: int = 2000
) -> dict:
    """
    Evaluate an article using the four STORM evaluation criteria.

    Criteria:
        1. Interest Level
        2. Coherence and Organization
        3. Relevance and Focus
        4. Broad Coverage
    """

    if not article or not article.strip():
        raise ValueError("Article cannot be empty.")

    print("\n[EVALUATION]: Article quality evaluation started")

    # Step 1: Count original words
    original_word_count = count_words(article)

    # Step 2: Trim article if necessary
    if original_word_count > max_words:
        print(
            f"Article exceeds {max_words} words. "
            "Trimming article for evaluation..."
        )

        evaluation_article = trim_article(
            article=article,
            max_words=max_words
        )
    else:
        evaluation_article = article

    evaluated_word_count = count_words(evaluation_article)

    print(f"Original word count: {original_word_count}")
    print(f"Evaluated word count: {evaluated_word_count}")

    # Step 3: Prepare evaluator prompt
    system_message = article_evaluation_instructions.format(
        article=evaluation_article
    )

    # Step 4: Invoke structured LLM
    structured_llm = llm_google.with_structured_output(
        ArticleEvaluation
    )

    response = structured_llm.invoke(
        [
            SystemMessage(content=system_message),
            HumanMessage(
                content="Evaluate the article according to the given rubrics."
            )
        ]
    )

    # Step 5: Calculate average score
    scores = [
        response.interest_level.score,
        response.coherence_and_organization.score,
        response.relevance_and_focus.score,
        response.broad_coverage.score
    ]

    average_score = round(sum(scores) / len(scores), 2)

    print("\n[EVALUATION]: Article quality evaluation completed")
    print(f"Average score: {average_score}/5")

    return {
        "evaluation": response.model_dump(),
        "average_score": average_score,
        "original_word_count": original_word_count,
        "evaluated_word_count": evaluated_word_count
    }
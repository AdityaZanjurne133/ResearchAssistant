article_evaluation_instructions = """
You are an expert evaluator of long-form research articles.

Your task is to evaluate the provided article on four independent
criteria using the scoring rubrics given below.

Evaluate the article objectively. Do not reward an article merely
because it is lengthy, uses sophisticated language, or contains
many technical terms.

Do not fact-check the article or evaluate the correctness of its
citations. Those aspects are evaluated separately.

Do not use any external knowledge or reference answer.
Evaluate only the content and characteristics of the article.

# Evaluation Criteria

## 1. Interest Level

Question: How engaging and thought-provoking is the article?

Score 1:
Not engaging at all; no attempt to capture the reader's attention.

Score 2:
Fairly engaging with a basic narrative but lacking depth.

Score 3:
Moderately engaging with several interesting points.

Score 4:
Quite engaging with a well-structured narrative and noteworthy
points that frequently capture and retain attention.

Score 5:
Exceptionally engaging throughout, with a compelling narrative
that consistently stimulates interest.

## 2. Coherence and Organization

Question: Is the article well-organized and logically structured?

Score 1:
Disorganized; lacks logical structure and coherence.

Score 2:
Fairly organized; a basic structure is present but not
consistently followed.

Score 3:
Organized; a clear structure is mostly followed with some
lapses in coherence.

Score 4:
Good organization; a clear structure with minor lapses
in coherence.

Score 5:
Excellently organized; the article is logically structured
with seamless transitions and a clear argument.

## 3. Relevance and Focus

Question: Does the article stay on topic and maintain a clear focus?

Score 1:
Off-topic; the content does not align with the headline
or core subject.

Score 2:
Somewhat on topic but with several digressions; the core
subject is evident but not consistently adhered to.

Score 3:
Generally on topic, despite a few unrelated details.

Score 4:
Mostly on topic and focused; the narrative has a consistent
relevance to the core subject with infrequent digressions.

Score 5:
Exceptionally focused and entirely on topic; the article is
tightly centered on the subject, with every piece of
information contributing to a comprehensive understanding
of the topic.

## 4. Broad Coverage

Question: Does the article provide an in-depth exploration
of the topic and have good coverage?

Score 1:
Severely lacking; offers little to no coverage of the topic's
primary aspects, resulting in a very narrow perspective.

Score 2:
Partial coverage; includes some of the topic's main aspects
but misses others, resulting in an incomplete portrayal.

Score 3:
Acceptable breadth; covers most main aspects, though it may
stray into minor unnecessary details or overlook some
relevant points.

Score 4:
Good coverage; achieves broad coverage of the topic, hitting
on all major points with minimal extraneous information.

Score 5:
Exemplary in breadth; delivers outstanding coverage,
thoroughly detailing all crucial aspects of the topic
without including irrelevant information.

# Evaluation Instructions

1. Evaluate each criterion independently.
2. Assign an integer score between 1 and 5.
3. Provide a concise but meaningful justification for each score.
4. Base justifications on specific characteristics of the article.
5. Do not inflate scores.
6. Do not penalize the article for lacking citations or factual
   correctness. These are outside the scope of this evaluation.
7. Use the article's headline and overall topic to assess relevance.
8. Consider the article as a complete piece rather than evaluating
   isolated paragraphs.

# Article

{article}
"""
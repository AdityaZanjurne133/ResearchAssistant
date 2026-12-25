
from langchain_core.messages import SystemMessage, HumanMessage

from src.schemas.evaluation import CitationAssessment
from src.prompts.evaluation.citation_evaluation import (
    citation_evaluation_instructions
)
from src.evaluation.text_processing import parse_article_body, extract_sentences
from src.evaluation.evidence_retrieval import load_trace_records, build_evidence_index, match_sentences_with_evidence
from src.evaluation.metrics import calculate_citation_metrics
from src.config import llm_google, llm_120b

import os
from tqdm import tqdm

def format_evidence(documents: list[dict]) -> str:
    """Format retrieved document versions for the evaluator."""

    evidence_parts = []

    for i, document in enumerate(documents):

        evidence_id = (
            f"trace_{document['trace_id']}_"
            f"document_{document['document_id']}"
        )

        evidence_parts.append(
            f"""
<Evidence id="{evidence_id}">
Source: {document['source']}
Title: {document.get('title')}
Trace question: {document.get('question')}

Content:
{document['content']}
</Evidence>
"""
        )

    return "\n\n".join(evidence_parts)


def evaluate_citation(
    sentence: str,
    citation_url: str,
    documents: list[dict],
    llm
) -> dict:
    """Evaluate whether retrieved documents support an article sentence."""

    if not documents:
        return {
            "citation_url": citation_url,
            "verdict": "missing_evidence",
            "reasoning": "No matching source documents were retrieved.",
            "supporting_quotes": [],
            "unsupported_aspects": []
        }

    structured_llm = llm.with_structured_output(
        CitationAssessment
    )

    evidence = format_evidence(documents)

    messages = [
        SystemMessage(
            content=citation_evaluation_instructions
        ),
        HumanMessage(
            content=f"""
Article claim:
{sentence}

Cited source URL:
{citation_url}

Retrieved source evidence:
{evidence}

Assess whether this source supports the article claim.
"""
        )
    ]

    assessment = structured_llm.invoke(messages)

    return {
        "citation_url": citation_url,
        **assessment.model_dump()
    }


def evaluate_article_citations(
    enriched_sentences: list[dict],
    llm
) -> list[dict]:
    """Evaluate every sentence against each of its cited sources."""

    evaluated_sentences = []

    for sentence_record in tqdm(enriched_sentences, desc="Sentence records evaluated"):

        sentence = sentence_record["sentence"]
        citation_assessments = []

        for citation_url in sentence_record.get("citation_urls", []):

            documents = sentence_record.get(
                "evidence_by_citation", {}
            ).get(citation_url, [])

            assessment = evaluate_citation(
                sentence=sentence,
                citation_url=citation_url,
                documents=documents,
                llm=llm
            )

            citation_assessments.append(assessment)

        evaluated_sentences.append({
            **sentence_record,
            "citation_assessments": citation_assessments
        })

    return evaluated_sentences


def aggregate_sentence_verdict(assessments: list[dict]) -> str:

    if not assessments:
        return "not_evaluated"

    verdicts = [a["verdict"] for a in assessments]

    if "missing_evidence" in verdicts:
        # Do not mistake unavailable evidence for unsupported claims.
        if all(v == "missing_evidence" for v in verdicts):
            return "not_evaluated"

    if "supported" in verdicts:
        return "supported"

    if "partially_supported" in verdicts:
        return "partially_supported"

    if all(v in {"unsupported", "irrelevant"} for v in verdicts):
        return "unsupported"

    return "not_evaluated"


def add_sentence_verdicts(
    evaluated_sentences: list[dict]
) -> list[dict]:

    results = []

    for sentence in evaluated_sentences:

        verdict = aggregate_sentence_verdict(
            sentence["citation_assessments"]
        )

        results.append({
            **sentence,
            "sentence_verdict": verdict
        })

    return results

def run_citation_evaluation(body: str, trace_file_dir: str):
    # Extract sentences from article body
    parsed_sections = parse_article_body(body)
    extracted_sentences = extract_sentences(parsed_sections)

    trace_records = load_trace_records(os.path.join(trace_file_dir, "traces.jsonl"))
    
    # Build evidence index
    evidence_index = build_evidence_index(trace_records)

    # Match evidence with article sentences
    enriched_sentences = match_sentences_with_evidence(
        extracted_sentences,
        evidence_index
    )

    evaluated_sentences = evaluate_article_citations(
        enriched_sentences=enriched_sentences,
        llm=llm_120b
    )

    # Find final verdict for every evaluated sentence
    sentence_evaluations = add_sentence_verdicts(
        evaluated_sentences
    )

    # Compute metrics
    citation_metrics = calculate_citation_metrics(sentence_evaluations)

    return citation_metrics

# def validate_supporting_quotes():
#     refined_evidence_index = {}
#     for url in evidence_index.keys():
#         combined_content = ""
#         for evidence in evidence_index[url]:
#             combined_content += evidence["title"].lower() + " \n " + evidence["content"].lower() + " \n\n "
#         refined_evidence_index[url] = combined_content

#     for sentence in evaluated_sentences:
#         for assessment in sentence["citation_assessments"]:
#             if "unsupported" not in assessment["verdict"] and "irrelevant" not in assessment["verdict"]:
#                 url = assessment["citation_url"]
#                 print(assessment["supporting_quotes"])
#                 for sentence_evidence in assessment["supporting_quotes"]:
#                     if sentence_evidence["quote"].lower() not in refined_evidence_index[url]:
#                         quote_problem_message = f"""
#                             Quote: {sentence_evidence["quote"]}

#                             not present in 

#                             URL: {url}
#                             evidence_id: {sentence_evidence["evidence_id"]}
#                         """
#                         print(quote_problem_message)
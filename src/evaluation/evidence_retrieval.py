
import re
import html
import json

from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


DOCUMENT_PATTERN = re.compile(
    r"<Document\b([^>]*)>(.*?)</Document\s*>",
    re.DOTALL | re.IGNORECASE
)

ATTRIBUTE_PATTERN = re.compile(
    r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""",
    re.DOTALL
)


def normalize_url(url: str) -> str:
    """Normalize URLs conservatively for matching."""

    url = html.unescape(url.strip())

    # Remove accidental surrounding punctuation.
    url = url.rstrip(".,;")

    parsed = urlsplit(url)

    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()

    # Remove default ports.
    if scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]
    elif scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]

    # Ignore fragments, but preserve query parameters.
    return urlunsplit((
        scheme,
        netloc,
        parsed.path,
        parsed.query,
        ""
    ))


def extract_document_blocks(context: str) -> list[dict]:
    """Extract Document blocks and their metadata from a context string."""

    documents = []

    for match in DOCUMENT_PATTERN.finditer(context):

        attributes = {
            key.lower(): html.unescape(value)
            for key, _, value in ATTRIBUTE_PATTERN.findall(match.group(1))
        }

        source = attributes.get("source")

        if not source:
            continue

        documents.append({
            "source": source,
            "normalized_source": normalize_url(source),
            "title": attributes.get("title"),
            "content": match.group(2).strip()
        })

    return documents


def build_evidence_index(trace_records: list[dict]) -> dict:
    """Build an index mapping source URLs to all retrieved document versions."""

    evidence_index = {}

    for trace_id, trace in enumerate(trace_records):

        contexts = trace.get("context", [])

        if isinstance(contexts, str):
            contexts = [contexts]

        for context in contexts:

            if not isinstance(context, str):
                continue

            documents = extract_document_blocks(context)

            for document_id, document in enumerate(documents):

                source_key = document["normalized_source"]

                evidence = {
                    **document,
                    "trace_id": trace_id,
                    "document_id": document_id,
                    "model_name": trace.get("model_name"),
                    "question": trace.get("question"),
                    "answer": trace.get("answer"),
                    "is_valid": trace.get("is_valid")
                }

                evidence_index.setdefault(source_key, []).append(evidence)

    return evidence_index


def load_trace_records(trace_path: str | Path) -> list[dict]:
    """Load trace records from a JSONL file."""

    records = []

    with open(trace_path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()

            if line:
                json_line = json.loads(line)
                if json_line["is_valid"] == True:
                    records.append(json_line)

    return records


def match_sentences_with_evidence(
    sentences: list[dict],
    evidence_index: dict
) -> list[dict]:
    """Attach all available evidence documents to each cited sentence."""

    enriched_sentences = []

    for sentence in sentences:

        evidence_by_citation = {}
        unmatched_citation_urls = []

        for url in sentence.get("citation_urls", []):

            normalized_url = normalize_url(url)

            matching_documents = evidence_index.get(
                normalized_url, []
            )

            if matching_documents:
                evidence_by_citation[url] = matching_documents
            else:
                unmatched_citation_urls.append(url)

        enriched_sentences.append({
            **sentence,
            "evidence_by_citation": evidence_by_citation,
            "unmatched_citation_urls": unmatched_citation_urls
        })

    return enriched_sentences


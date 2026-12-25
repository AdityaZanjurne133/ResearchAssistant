from tavily import TavilyClient
from urllib.parse import urlparse

from datetime import datetime, timezone
import json
import re
import os
from dotenv import load_dotenv

load_dotenv()

BASE_PROJECT_PATH = os.getenv("BASE_PROJECT_PATH")

class ValidationError(Exception):
    pass

class ValidationError_Retry(Exception):
    pass

# Extract text from the response and return text only.
def get_google_llm_response_content(response):
    return response.content[0]["text"]

logs_file_path = os.path.join(BASE_PROJECT_PATH, "logs/llm_usage.jsonl")
traces_file_path = os.path.join(BASE_PROJECT_PATH, "logs/traces.jsonl")
client = TavilyClient()
# open(logs_file_path, "w").close()

# Lambda function to concat all the values present in a dictionary
concat_article = lambda article: "\n\n".join(map(str, article.values()))

# Matches:
# [1] https://example.com
# [1] Source title - https://example.com
SOURCE_PATTERN = re.compile(
    r"^\s*\[(\d+)\]\s*(.*?)\s*[-–—:]\s*(https?://\S+)\s*$"
    r"|^\s*\[(\d+)\]\s*(https?://\S+)\s*$",
    re.MULTILINE
)

CITATION_PATTERN = re.compile(
    r"\[(\d+(?:\s*,\s*\d+)*)\]"
)

def extract_llm_metadata(response):
    """Extract model information, run ID, and token usage."""

    usage = response.usage_metadata or {}
    response_meta = response.response_metadata or {}

    return {
        "model_name": response_meta.get("model_name"),
        "run_id": response.id,
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
        "reasoning_tokens": usage.get(
            "output_token_details", {}
        ).get("reasoning", 0),
        "provider": response_meta.get("model_provider")
    }

def log_llm_usage(
    response, 
    filename=logs_file_path, 
    node_name=None
):
    """Append LLM invocation metadata to a JSONL file."""

    metadata = extract_llm_metadata(response=response)

    metadata["node_name"] = node_name
    metadata["timestamp"] = datetime.now(timezone.utc).isoformat()

    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(metadata) + "\n")

def validate_urls(urls: list[str]) -> list[str]:
    valid_urls = []

    for url in urls:
        try:
            parsed = urlparse(url)

            if (
                parsed.scheme in ("http", "https")
                and parsed.netloc
            ):
                valid_urls.append(url)

        except Exception:
            continue

    return list(dict.fromkeys(valid_urls))

def tavily_web_search_and_extract(query: str):

    # Step 1: Search
    search_results = client.search(
        query=query,
        search_depth="advanced",
        max_results=10
    )

    print("\nSearch results:")
    for result in search_results["results"]:
        print(
            f"Score: {result.get("score")},",
            f"URL: {result.get("url")}"
        )

    # Step 2: Filter relevant URLs
    relevant_urls = [
        result["url"]
        for result in sorted(
            search_results["results"],
            key=lambda x: x["score"],
            reverse=True
        )
        if result["score"] > 0.5
    ]

    if len(relevant_urls) == 0:
        raise ValidationError_Retry("URLs found have irrelevant content. Please try a different search query.")

    print("\nRelevant URLs:")
    for url in relevant_urls:
        print(f"URL: {repr(url)}")

    relevant_urls = validate_urls(relevant_urls)

    if not relevant_urls:
        print("No valid URLs found.")
        return None

    # Step 3: Extract relevant content
    extracted = client.extract(
        urls=relevant_urls[:3],
        query=query,
        extract_depth="advanced",
        format="markdown",
        chunks_per_source=3
    )

    return extracted

def log_question_context_answer(model_name: str, question: str, context: list, answer: str, is_valid: bool):
    """Append the question, extracted context and the generated answer into a trace file."""
    # model_name = response.response_metadata.get("model_name")

    trace = {}
    trace["model_name"] = model_name
    trace["question"] = question
    trace["context"] = context
    trace["answer"] = answer
    trace["is_valid"] = is_valid

    with open(file=traces_file_path, mode="a", encoding="utf-8") as f:
        f.write(json.dumps(trace) + "\n")

def format_sources(text: str):

    counter = 0

    def replace_source(match):
        nonlocal counter
        counter += 1

        # Handle both source formats
        if match.group(3):
            title = match.group(2).strip()
            url = match.group(3).rstrip(".,;")
        else:
            title = ""
            url = match.group(5).rstrip(".,;")

        label = title if title else url

        return f"\n{counter}. [{label}]({url})"

    # Format source entries
    text = SOURCE_PATTERN.sub(replace_source, text)

    # Remove malformed source-reference lines
    text = re.sub(
        r"^\s*\[\d+\].*$",
        "",
        text,
        flags=re.MULTILINE
    )

    # Remove inline citation markers
    text = CITATION_PATTERN.sub("", text)

    # Remove alternative citation markers
    text = re.sub(r"【\d+】", "", text)

    return text

def map_sources_to_paragraphs(article: str = None):

    if not article:
        return {}, {}

    # Extract source references
    sources = {}

    for match in SOURCE_PATTERN.finditer(article):

        if match.group(3):
            source_id = int(match.group(1))
            url = match.group(3).rstrip(".,;")
        else:
            source_id = int(match.group(4))
            url = match.group(5).rstrip(".,;")

        sources[source_id] = url

    # Remove source-reference lines
    article_text = SOURCE_PATTERN.sub("", article)

    # Remove malformed source-reference lines
    article_text = re.sub(
        r"^\s*\[\d+\].*$",
        "",
        article_text,
        flags=re.MULTILINE
    )

    # Split into paragraphs
    paragraphs = [
        p.strip()
        for p in re.split(r"\n\s*\n", article_text)
        if p.strip()
    ]

    mapped_pieces = {}
    mapped_sources = {}

    for part_number, paragraph in enumerate(paragraphs):

        mapped_pieces[part_number] = paragraph

        citation_ids = {
            int(source_id)
            for group in CITATION_PATTERN.findall(paragraph)
            for source_id in group.split(",")
        }

        # Preserve citation order while deduplicating URLs
        urls = list(dict.fromkeys(
            sources[source_id]
            for source_id in sorted(citation_ids)
            if source_id in sources
        ))

        if urls:
            mapped_sources[part_number] = "\n".join(urls)

    return mapped_pieces, mapped_sources

def format_final_markdown(article: str = None):

    if not article:
        return {}, {}

    # Map paragraphs using ORIGINAL article
    mapped_pieces, mapped_sources = map_sources_to_paragraphs(
        article=article
    )

    # Format article for display
    formatted_article = format_sources(article)

    return mapped_pieces, mapped_sources

    # Write output
    # with open("output.md", "w", encoding="utf-8") as f:
    #     f.write(result)

    # return result
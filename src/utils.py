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
    # Remove source lines that don't contain an HTTPS URL
    text = re.sub(
        r'^\s*\[\d+\]\s+(?!https://)\S+.*\n?',
        '',
        text,
        flags=re.MULTILINE
    )
    
    # Remove inline citation markers
    # text = re.sub(r'【\d+】', '', text)
    text = re.sub(r'\[\d+(?:\s*,\s*\d+)*\]?', '', text)

    # Replace source labels [2], [3], etc. with sequential numbering
    counter = 0

    def replace_number(match):
        nonlocal counter
        counter += 1
        # print(match.group(1))
        return f"\n{counter}. {match.group(1)}"

    # Match source links on separate lines
    text = re.sub(
        # r'^\[\d+\]\s+(https?://\S+)',
        r'^\s+(https?://\S+)',
        replace_number,
        text,
        flags=re.MULTILINE
    )

    return text

def map_sources_to_paragraphs(article: str = None):
    pattern = re.compile(r"^(\d+)\.\s+(https?://\S+)", re.MULTILINE)
    matches = list(pattern.finditer(article))

    # print(f"Found {len(matches)} matches\n")

    part_number = 0
    mapped_sources = {}
    mapped_pieces = {}

    # Text before the first numbered link
    if matches and matches[0].start() > 0:
        mapped_pieces[part_number] = article[:matches[0].start()].strip()

    urls = ""
    for i, m in enumerate(matches):
        number, url = m.group(1), m.group(2)
        # The segment runs from the end of this match to the start of the next one
        end = matches[i + 1].start() if i + 1 < len(matches) else len(article)
        segment = article[m.end():end].strip()

        urls += url+"\n"
        if segment:
            mapped_sources[part_number] = urls
            urls = ""

            part_number += 1
            mapped_pieces[part_number] = segment

    return mapped_pieces, mapped_sources

def format_final_markdown(article: str = None):
    # Read input
    # with open("input.md", "r", encoding="utf-8") as f:
    #     content = f.read()

    # Transform
    result = format_sources(article)
    return map_sources_to_paragraphs(article=result)

    # Write output
    # with open("output.md", "w", encoding="utf-8") as f:
    #     f.write(result)

    # return result
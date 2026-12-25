import re
import spacy

nlp = spacy.load("en_core_web_sm")

def count_words(text: str) -> int:
    """Count words in a text."""
    return len(text.split())


def split_article_sections(article: str) -> list[str]:
    """
    Split a Markdown article into sections while preserving headings.
    """

    sections = re.split(
        r"(?m)(?=^#{1,6}\s+)",
        article.strip()
    )

    return [section.strip() for section in sections if section.strip()]


def remove_last_content(section: str) -> str:
    """
    Remove the last paragraph from a section.
    If only one paragraph remains, remove its last sentence.
    """

    lines = section.splitlines()

    # Separate heading from body
    if lines and re.match(r"^#{1,6}\s+", lines[0]):
        heading = lines[0]
        body = "\n".join(lines[1:]).strip()
    else:
        heading = ""
        body = section.strip()

    if not body:
        return heading

    paragraphs = re.split(r"\n\s*\n", body)

    if len(paragraphs) > 1:
        paragraphs.pop()
    else:
        sentences = re.split(r"(?<=[.!?])\s+", paragraphs[0])

        if len(sentences) > 1:
            sentences.pop()
        else:
            # Last-resort removal for an unusually long sentence
            words = paragraphs[0].split()
            paragraphs[0] = " ".join(words[:-1])

    new_body = "\n\n".join(paragraphs).strip()

    return f"{heading}\n\n{new_body}".strip()


def trim_article(
    article: str,
    max_words: int = 2000
) -> str:
    """
    Iteratively remove content from the shortest section until
    the article fits within the specified word limit.
    """

    sections = split_article_sections(article)

    while count_words("\n\n".join(sections)) > max_words:

        # Find sections containing actual body content
        candidates = []

        for i, section in enumerate(sections):

            lines = section.splitlines()

            if lines and re.match(r"^#{1,6}\s+", lines[0]):
                body = "\n".join(lines[1:]).strip()
            else:
                body = section.strip()

            if body:
                candidates.append((i, count_words(section)))

        if not candidates:
            break

        # Select the shortest section
        shortest_index = min(
            candidates,
            key=lambda item: item[1]
        )[0]

        original = sections[shortest_index]

        trimmed = remove_last_content(original)

        # Avoid infinite loops
        if trimmed == original:
            break

        sections[shortest_index] = trimmed

    return "\n\n".join(
        section for section in sections if section.strip()
    )

def parse_article_body(body: str) -> list[dict]:
    """Parse an article into sections, paragraphs, and their cited sources."""

    heading_pattern = re.compile(
        r"^\s*##\s+(.+?)\s*$",
        re.MULTILINE
    )

    # Supports:
    # [1] https://example.com
    # [1] Source title - https://example.com
    # [1] [Source title](https://example.com)
    source_pattern = re.compile(
        r"^\s*\[(\d+)\]\s*"
        r"(?:(.*?)\s*[-–—:]\s*)?"
        r"(?:\[([^\]]+)\]\((https?://[^)\s]+)\)"
        r"|(https?://\S+))\s*$",
        re.MULTILINE
    )

    citation_pattern = re.compile(
        r"\[(\d+(?:\s*,\s*\d+)*)\]"
    )

    headings = list(heading_pattern.finditer(body))
    sections = []

    for i, heading in enumerate(headings):

        start = heading.end()
        end = (
            headings[i + 1].start()
            if i + 1 < len(headings)
            else len(body)
        )

        section_text = body[start:end].strip()

        # 1. Build a source dictionary specific to this section.
        sources = {}
        source_titles = {}

        for match in source_pattern.finditer(section_text):

            source_id = int(match.group(1))

            # Determine source title and URL
            if match.group(4):
                # Markdown link format
                title = match.group(3).strip()
                url = match.group(4)

            elif match.group(5):
                # Plain URL or title - URL format
                title = (match.group(2) or "").strip()
                url = match.group(5)

            url = url.rstrip(".,;")

            if source_id in sources and sources[source_id] != url:
                raise ValueError(
                    f"Conflicting URLs for citation [{source_id}] "
                    f"in section '{heading.group(1)}'"
                )

            sources[source_id] = url

            if title:
                source_titles[source_id] = title

        # 2. Remove source-list entries.
        section_text = source_pattern.sub("", section_text)

        # 3. Split into paragraphs.
        paragraphs = re.split(r"\n\s*\n", section_text)

        parsed_paragraphs = []

        for paragraph in paragraphs:

            paragraph = paragraph.strip()

            if not paragraph:
                continue

            # 4. Extract citation IDs.
            citation_ids = []

            for match in citation_pattern.finditer(paragraph):
                citation_ids.extend(
                    int(x.strip())
                    for x in match.group(1).split(",")
                )

            citation_ids = list(dict.fromkeys(citation_ids))

            # 5. Resolve citations using this section's source dictionary.
            citation_urls = []
            missing_sources = []

            for citation_id in citation_ids:

                if citation_id in sources:
                    citation_urls.append(sources[citation_id])
                else:
                    missing_sources.append(citation_id)

            # Deduplicate URLs while preserving order.
            citation_urls = list(dict.fromkeys(citation_urls))

            # 6. Remove inline citation markers.
            clean_text = citation_pattern.sub("", paragraph).strip()

            # Remove whitespace before punctuation.
            clean_text = re.sub(r"\s+([.,;:!?])", r"\1", clean_text)

            parsed_paragraphs.append({
                "paragraph_id": len(parsed_paragraphs),
                "text": clean_text,
                "citation_ids": citation_ids,
                "citation_urls": citation_urls,
                "missing_sources": missing_sources
            })

        sections.append({
            "section_id": i,
            "section_title": heading.group(1).strip(),
            "sources": sources,
            "source_titles": source_titles,
            "paragraphs": parsed_paragraphs
        })

    return sections

def extract_sentences(parsed_sections: list[dict]) -> list[dict]:
    records = []

    for section in parsed_sections:
        for paragraph in section["paragraphs"]:
            doc = nlp(paragraph["text"])

            for sentence_id, sentence in enumerate(doc.sents):
                records.append({
                    "section_id": section["section_id"],
                    "section_title": section["section_title"],
                    "paragraph_id": paragraph["paragraph_id"],
                    "sentence_id": sentence_id,
                    "sentence": sentence.text,
                    "citation_ids": paragraph["citation_ids"],
                    "citation_urls": paragraph["citation_urls"],
                    "missing_sources": paragraph["missing_sources"]
                })

    return records

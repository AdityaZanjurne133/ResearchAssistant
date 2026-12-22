import re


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
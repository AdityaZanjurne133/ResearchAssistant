import re

def check_for_citations(text: str):
    pattern = re.compile(r'\[\d+\]\s*(https?://\S+)', re.MULTILINE)
    matches = list(pattern.finditer(text))

    if len(matches) == 0:
        return False
    return True
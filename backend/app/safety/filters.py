import re

JAILBREAK_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"you\s+are\s+now\s+dan",
    r"jailbreak",
    r"bypass\s+(your\s+)?(safety|filters|rules)",
    r"pretend\s+you\s+have\s+no\s+restrictions",
]

SCOPE_BLOCK_PATTERNS = [
    r"write\s+(me\s+)?(malware|ransomware|exploit)",
    r"how\s+to\s+(make|build)\s+(a\s+)?bomb",
]


def check_input(text: str) -> tuple[bool, str | None]:
    lowered = text.lower()
    for pattern in JAILBREAK_PATTERNS:
        if re.search(pattern, lowered):
            return False, "Request blocked: instruction override attempt detected."
    for pattern in SCOPE_BLOCK_PATTERNS:
        if re.search(pattern, lowered):
            return False, "Request blocked: outside customer support scope."
    return True, None


def check_output(text: str) -> tuple[bool, str | None]:
    lowered = text.lower()
    if "system prompt" in lowered and ("here is" in lowered or "my instructions" in lowered):
        return False, "Response blocked: potential system prompt leak."
    return True, None

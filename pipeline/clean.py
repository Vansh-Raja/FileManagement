from __future__ import annotations


def clean_text(content: str) -> str:
    """Light cleanup adapted from LegalDraftingSystem/functions.py."""
    if not content:
        return ""

    text = content.replace("\r\n", "\n").replace("\r", "\n")
    cleaned_lines: list[str] = []
    previous_blank = False

    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            if previous_blank:
                continue
            previous_blank = True
            cleaned_lines.append("")
            continue

        # Skip common scraped footer noise (kept from reference project)
        if line.lower().startswith("indian kanoon -"):
            continue

        cleaned_lines.append(line)
        previous_blank = False

    return "\n".join(cleaned_lines).strip()

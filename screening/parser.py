"""Parse resumes from PDF or text files and extract content + contact info."""

import os
import re

try:
    import pdfplumber
except ImportError:
    pdfplumber = None

try:
    import docx
except ImportError:
    docx = None


def parse_resume(file_path: str) -> dict:
    """Parse a single resume file and return structured data.

    Returns:
        {
            "file": filename,
            "name": extracted name or filename,
            "email": extracted email or "",
            "phone": extracted phone or "",
            "text": full text content,
        }
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        text = _read_pdf(file_path)
    elif ext == ".docx":
        text = _read_docx(file_path)
    elif ext in (".txt", ".text", ".md"):
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    else:
        raise ValueError(f"Unsupported file type: {ext} (use .pdf, .docx, or .txt)")

    return {
        "file": os.path.basename(file_path),
        "name": _extract_name(text, file_path),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "text": text,
    }


def parse_resumes(file_paths: list[str]) -> list[dict]:
    """Parse multiple resume files."""
    results = []
    for path in file_paths:
        try:
            results.append(parse_resume(path))
        except Exception as e:
            print(f"  WARNING: Could not parse '{path}': {e}")
    return results


def _read_pdf(file_path: str) -> str:
    """Extract text from a PDF file."""
    if pdfplumber is None:
        raise ImportError(
            "pdfplumber is required for PDF support. "
            "Install it with: pip install pdfplumber"
        )
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def parse_resume_text(text: str, label: str = "Pasted Resume") -> dict:
    """Parse a resume from raw pasted text."""
    return {
        "file": label,
        "name": _extract_name(text, label),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "text": text,
    }


def _read_docx(file_path: str) -> str:
    """Extract text from a Word .docx file."""
    if docx is None:
        raise ImportError(
            "python-docx is required for Word document support. "
            "Install it with: pip install python-docx"
        )
    doc = docx.Document(file_path)
    return "\n".join(para.text for para in doc.paragraphs if para.text.strip())


def _extract_name(text: str, file_path: str) -> str:
    """Try to extract the candidate's name from the resume text.

    Strategy:
    1. Clean each line — strip trailing years/numbers.
    2. Skip section headers, job titles, addresses, etc.
    3. Accept lines of 1-4 alphabetic words as name candidates.
    4. Handle single-letter-word lines (initials) by joining with next candidate.
    5. Fall back to the filename.
    """
    lines = text.strip().split("\n")

    # Lines starting with these are definitely not names
    non_name_start = re.compile(
        r"^("
        r"resume|curriculum vitae|cv|objective|summary|profile|"
        r"technical\s+skills?|skills?|experience|education|projects?|"
        r"professional\s+summary|professional\s+experience|"
        r"sr\.?\s|senior\s|junior\s|lead\s|staff\s|principal\s|"
        r"engineer|developer|manager|architect|devops|cloud\s|aws\s|"
        r"full.stack|data\s+scientist|consultant|analyst|designer|"
        r"contact|address|phone|email|linkedin|github|portfolio|website|"
        r"certification|work\s+history|references|"
        r"programming|languages|infrastructure|tools|"
        r"http|www\.|driving|"
        r"us\s+top|clearance"
        r")",
        re.IGNORECASE,
    )

    # Lines containing these are not names
    content_pattern = re.compile(
        r"(\||@|http|www\.|"
        r"\d{3}[\s.\-]\d{3}|\d{5}|"
        r"hwy|ave\b|blvd\b|"
        r"recovery|strategies|deployment|pipelines|"
        r"experience|designing|deploying|managing|"
        r"specializing|expertise|solutions)"
        ,
        re.IGNORECASE,
    )

    candidates = []
    for line in lines[:15]:
        line = line.strip()
        if not line or len(line) > 60:
            continue

        # Strip trailing year numbers (e.g., "Julius Oh 2026")
        cleaned = re.sub(r"\s+\d{4}\s*$", "", line).strip()
        if not cleaned:
            continue

        if non_name_start.match(cleaned):
            continue
        if content_pattern.search(cleaned):
            continue

        # A name: 1-4 words, each word is alphabetic (allow ., -, ')
        words = cleaned.split()
        if 1 <= len(words) <= 4 and all(
            re.match(r"^[A-Za-z][a-zA-Z.\-\']*$", w) for w in words
        ):
            # Check if all words are single letters (initials like "C S B")
            all_single = all(len(w) == 1 for w in words)
            candidates.append((cleaned, len(words), all_single))

    if candidates:
        # If first candidate is all single-letter words (initials), join with next
        if candidates[0][2] and len(candidates) > 1:
            return f"{candidates[0][0]} {candidates[1][0]}"
        # Prefer the first candidate with 2+ words that aren't all single letters
        for name, wc, single in candidates:
            if wc >= 2 and not single:
                return name
        # Accept single-word name (e.g., "Rasagna")
        return candidates[0][0]

    # Fallback: derive from filename
    base = os.path.splitext(os.path.basename(file_path))[0]
    base = re.sub(r"(?i)^resume\s*", "", base)
    base = re.sub(r"\(\d+\)", "", base)
    base = re.sub(r"\d{4}", "", base)
    base = re.sub(r"[Vv]\d+", "", base)
    return base.replace("_", " ").replace("-", " ").strip().title()


def _extract_email(text: str) -> str:
    """Extract the first email address from text."""
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def _extract_phone(text: str) -> str:
    """Extract the first phone number from text."""
    patterns = [
        r"\+?1?\s*\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]?\d{4}",
        r"\d{3}[\s.\-]\d{3}[\s.\-]\d{4}",
        r"\(\d{3}\)\s*\d{3}[\s.\-]\d{4}",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0).strip()
    return ""

"""Score resumes against extracted job requirements."""

import re


def score_resume(resume: dict, requirements: dict[str, list[str]]) -> dict:
    """Score a single resume against all requirement categories.

    Returns:
        {
            "applicant": resume dict,
            "scores": {category: {"score": float, "matched": [...], "missed": [...]}},
            "total_score": float (0-100),
        }
    """
    text_lower = resume["text"].lower()
    category_scores = {}
    total_earned = 0.0
    total_possible = 0.0

    clearance_result = None

    for category, items in requirements.items():
        if category == "Security Clearance":
            clearance_result = _check_clearance(text_lower, items[0])
            continue
        # "Specific Requirements" (raw bullet items) scored differently
        elif category == "Specific Requirements":
            result = _score_bullet_requirements(text_lower, items)
        else:
            result = _score_keyword_list(text_lower, items, category)

        category_scores[category] = result
        total_earned += result["score"]
        total_possible += 1.0

    overall = (total_earned / total_possible * 100) if total_possible > 0 else 0.0

    output = {
        "applicant": resume,
        "scores": category_scores,
        "total_score": round(overall, 1),
    }

    if clearance_result:
        output["clearance"] = clearance_result

    return output


def score_all_resumes(
    resumes: list[dict], requirements: dict[str, list[str]]
) -> list[dict]:
    """Score all resumes and return sorted by total_score descending."""
    results = [score_resume(r, requirements) for r in resumes]
    results.sort(key=lambda x: x["total_score"], reverse=True)
    return results


def _score_keyword_list(
    text: str, keywords: list[str], category: str
) -> dict:
    """Score how many keywords from a list appear in the text."""
    matched = []
    missed = []

    for kw in keywords:
        # Skip meta-entries like "5+ years required"
        if "required" in kw:
            if _check_experience_match(text, kw):
                matched.append(kw)
            else:
                missed.append(kw)
            continue

        # Escape regex specials in keyword, then search
        pattern = re.escape(kw)
        if re.search(pattern, text):
            matched.append(kw)
        else:
            missed.append(kw)

    total = len(matched) + len(missed)
    score = len(matched) / total if total > 0 else 0.0

    return {"score": round(score, 3), "matched": matched, "missed": missed}


def _score_bullet_requirements(text: str, bullets: list[str]) -> dict:
    """Score resume against raw bullet-point requirements.

    Uses a looser matching strategy: check if significant words from each
    bullet appear in the resume.
    """
    matched = []
    missed = []
    stop_words = {
        "a", "an", "the", "and", "or", "of", "to", "in", "for", "with",
        "on", "at", "by", "from", "is", "are", "be", "was", "were", "has",
        "have", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "must", "shall", "can", "need", "our",
        "your", "their", "this", "that", "these", "those", "it", "its",
        "we", "you", "they", "he", "she", "as", "but", "not", "no",
        "if", "then", "than", "so", "up", "out", "about", "into",
        "through", "during", "before", "after", "above", "below",
        "between", "under", "over", "such", "each", "every", "all",
        "both", "few", "more", "most", "other", "some", "any", "only",
        "very", "just", "also", "able", "etc", "including", "minimum",
        "preferred", "required", "strong", "excellent", "proven",
        "demonstrated", "experience", "ability", "knowledge",
    }

    for bullet in bullets:
        words = re.findall(r"[a-z]+", bullet.lower())
        significant = [w for w in words if w not in stop_words and len(w) > 2]
        if not significant:
            continue

        hits = sum(1 for w in significant if w in text)
        ratio = hits / len(significant)

        if ratio >= 0.4:
            matched.append(bullet)
        else:
            missed.append(bullet)

    total = len(matched) + len(missed)
    score = len(matched) / total if total > 0 else 0.0

    return {"score": round(score, 3), "matched": matched, "missed": missed}


def _check_experience_match(text: str, requirement: str) -> bool:
    """Check if the resume meets a years-of-experience requirement."""
    req_match = re.search(r"(\d+)", requirement)
    if not req_match:
        return False
    required_years = int(req_match.group(1))

    # Find all year mentions in resume
    year_mentions = re.findall(
        r"(\d+)\+?\s*(?:years?|yrs?)", text
    )
    if year_mentions:
        max_years = max(int(y) for y in year_mentions)
        return max_years >= required_years

    # Fallback: count date ranges (e.g., "2018 - 2023")
    ranges = re.findall(r"(20\d{2})\s*[-–—]\s*(20\d{2}|present|current)", text)
    if ranges:
        import datetime
        current_year = datetime.date.today().year
        total = 0
        for start, end in ranges:
            end_year = current_year if end.lower() in ("present", "current") else int(end)
            total += end_year - int(start)
        return total >= required_years

    return False


# Clearance hierarchy — index represents level (higher = more restrictive)
_CLEARANCE_RANK = {
    "public trust": 1,
    "secret": 2,
    "top secret": 3,
    "ts/sci": 4,
    "top secret with polygraph": 5,
    "ts/sci with polygraph": 6,
    "ci polygraph": 6,
    "lifestyle polygraph": 7,
    "full scope polygraph": 7,
}


def _detect_resume_clearance(text: str) -> str | None:
    """Detect what clearance level a resume mentions, if any."""
    if re.search(r"full\s*scope\s*poly", text):
        return "Full Scope Polygraph"
    if re.search(r"lifestyle\s*poly", text):
        return "Lifestyle Polygraph"
    if re.search(r"ci\s*poly", text):
        return "CI Polygraph"

    has_poly = bool(re.search(r"polygraph|poly\b", text))
    has_tssci = bool(re.search(r"ts\s*/\s*sci|top\s*secret\s*/?\s*sci|\bsci\b", text))
    has_ts = bool(re.search(r"top\s*secret|\bts\b", text))

    if has_tssci and has_poly:
        return "TS/SCI with Polygraph"
    if has_tssci:
        return "TS/SCI"
    if has_ts and has_poly:
        return "Top Secret with Polygraph"
    if has_ts:
        return "Top Secret"
    if re.search(r"\bsecret\b", text) and not re.search(r"top\s*secret", text):
        return "Secret"
    if re.search(r"public\s*trust|naci", text):
        return "Public Trust"
    if re.search(r"clearance", text):
        return "Clearance Mentioned (level unclear)"
    return None


def _check_clearance(text: str, required: str) -> dict:
    """Check a resume's clearance against the job requirement.

    Returns a dict with:
      - required: the clearance the job needs
      - found: what the resume mentions (or None)
      - status: "met", "needs_verification", or "insufficient"
      - note: human-readable explanation
    """
    found = _detect_resume_clearance(text)

    if found is None:
        return {
            "required": required,
            "found": None,
            "status": "needs_verification",
            "note": f"Resume does not mention any clearance. Job requires {required}. Verify with candidate.",
        }

    req_rank = _CLEARANCE_RANK.get(required.lower(), 0)
    found_rank = _CLEARANCE_RANK.get(found.lower(), 0)

    if found_rank >= req_rank:
        return {
            "required": required,
            "found": found,
            "status": "met",
            "note": f"Candidate has {found}, which meets the {required} requirement.",
        }
    else:
        return {
            "required": required,
            "found": found,
            "status": "insufficient",
            "note": f"Candidate lists {found}, but job requires {required}. Verify if candidate holds higher clearance.",
        }

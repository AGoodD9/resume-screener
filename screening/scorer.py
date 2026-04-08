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

    for category, items in requirements.items():
        # "Specific Requirements" (raw bullet items) scored differently
        if category == "Specific Requirements":
            result = _score_bullet_requirements(text_lower, items)
        else:
            result = _score_keyword_list(text_lower, items, category)

        category_scores[category] = result
        total_earned += result["score"]
        total_possible += 1.0

    overall = (total_earned / total_possible * 100) if total_possible > 0 else 0.0

    return {
        "applicant": resume,
        "scores": category_scores,
        "total_score": round(overall, 1),
    }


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

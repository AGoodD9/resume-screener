"""Extract structured requirements from a job posting."""

import re


# Category patterns: map category names to keywords/phrases that signal them
CATEGORY_SIGNALS = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c\\+\\+", "c#", "ruby",
        "go", "golang", "rust", "swift", "kotlin", "scala", "php", "perl",
        "r\\b", "matlab", "sql", "html", "css", "bash", "shell", "powershell",
        "objective-c", "dart", "lua", "haskell", "elixir", "clojure",
    ],
    "Frameworks & Libraries": [
        "react", "angular", "vue", "django", "flask", "fastapi", "spring",
        "express", "node\\.?js", "next\\.?js", "nuxt", "rails", "laravel",
        "asp\\.net", "\\.net", "tensorflow", "pytorch", "keras", "pandas",
        "numpy", "scikit-learn", "spark", "hadoop", "airflow", "celery",
        "bootstrap", "tailwind", "jquery", "svelte", "remix", "gatsby",
    ],
    "Cloud & Infrastructure": [
        "aws", "azure", "gcp", "google cloud", "amazon web services",
        "docker", "kubernetes", "k8s", "terraform", "ansible", "jenkins",
        "ci/cd", "ci cd", "github actions", "gitlab", "circleci",
        "cloudformation", "helm", "vagrant", "nginx", "apache",
        "serverless", "lambda", "ec2", "s3", "ecs", "eks", "fargate",
    ],
    "Databases": [
        "sql", "mysql", "postgresql", "postgres", "mongodb", "redis",
        "elasticsearch", "dynamodb", "cassandra", "oracle", "sqlite",
        "mariadb", "neo4j", "graphql", "nosql", "firebase", "supabase",
        "couchdb", "memcached", "snowflake", "bigquery", "redshift",
    ],
    "Soft Skills": [
        "communication", "leadership", "teamwork", "team player",
        "problem.solving", "critical thinking", "analytical", "detail.oriented",
        "self.motivated", "organized", "multitask", "interpersonal",
        "presentation", "mentoring", "mentor", "collaboration", "collaborative",
        "creative", "adaptable", "flexible", "proactive", "time management",
    ],
    "Education": [
        "bachelor", "master", "phd", "doctorate", "degree", "b\\.?s\\.?",
        "m\\.?s\\.?", "m\\.?b\\.?a\\.?", "computer science", "engineering",
        "information technology", "certification", "certified", "diploma",
        "accredited", "university", "college",
    ],
    "Experience": [
        r"\d+\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:experience|exp)",
        "senior", "junior", "mid.level", "entry.level", "lead",
        "principal", "staff", "experience in", "experience with",
        "track record", "proven ability", "hands.on experience",
        "professional experience", "work experience",
    ],
    "Methodologies": [
        "agile", "scrum", "kanban", "waterfall", "devops", "devsecops",
        "test.driven", "tdd", "bdd", "pair programming", "code review",
        "microservices", "rest", "restful", "api", "graphql", "grpc",
        "event.driven", "domain.driven", "ddd", "solid", "design patterns",
        "oop", "functional programming",
    ],
    "Tools & Platforms": [
        "git", "github", "gitlab", "bitbucket", "jira", "confluence",
        "slack", "trello", "figma", "sketch", "postman", "swagger",
        "splunk", "datadog", "grafana", "prometheus", "kibana", "sentry",
        "new relic", "pagerduty", "linux", "unix", "windows server",
        "macos", "visual studio", "intellij", "vs code", "vim", "emacs",
    ],
    "Security": [
        "security", "oauth", "jwt", "authentication", "authorization",
        "encryption", "ssl", "tls", "https", "penetration testing",
        "vulnerability", "owasp", "soc.?2", "gdpr", "hipaa", "pci",
        "compliance", "firewall", "iam", "rbac", "sso", "saml",
    ],
}

# Patterns for extracting explicit requirement lines from the posting
REQUIREMENT_LINE_PATTERNS = [
    r"^[\s]*[-•*]\s+(.+)",                   # bullet points
    r"^[\s]*\d+[.)]\s+(.+)",                 # numbered lists
    r"(?:require|must have|need|essential|mandatory)[:\s]+(.+)",
    r"(?:preferred|nice to have|bonus|desired|plus)[:\s]+(.+)",
]


# Clearance levels ranked from lowest to highest
CLEARANCE_LEVELS = [
    ("poly", "Polygraph"),
    ("full scope polygraph", "Full Scope Polygraph"),
    ("ci poly", "CI Polygraph"),
    ("lifestyle poly", "Lifestyle Polygraph"),
    ("ts/sci", "TS/SCI"),
    ("ts / sci", "TS/SCI"),
    ("top secret/sci", "TS/SCI"),
    ("top secret / sci", "TS/SCI"),
    ("sci", "TS/SCI"),
    ("top secret", "Top Secret"),
    ("ts ", "Top Secret"),
    ("secret", "Secret"),
    ("public trust", "Public Trust"),
    ("naci", "Public Trust"),
    ("moderate risk", "Public Trust"),
    ("clearance", "Clearance Required (level unspecified)"),
]


def _extract_clearance(text: str) -> str | None:
    """Extract the security clearance level required by the job posting.

    Returns the highest clearance level found, or None if not mentioned.
    """
    text_lower = text.lower()

    # Check from highest to lowest priority
    has_poly = bool(re.search(r"polygraph|poly\b", text_lower))

    if re.search(r"full\s*scope\s*poly", text_lower):
        return "Full Scope Polygraph"
    if re.search(r"lifestyle\s*poly", text_lower):
        return "Lifestyle Polygraph"
    if re.search(r"ci\s*poly", text_lower):
        return "CI Polygraph"

    has_tssci = bool(re.search(r"ts\s*/\s*sci|top\s*secret\s*/?\s*sci|\bsci\b", text_lower))
    has_ts = bool(re.search(r"top\s*secret|\bts\b", text_lower))

    if has_tssci and has_poly:
        return "TS/SCI with Polygraph"
    if has_tssci:
        return "TS/SCI"
    if has_ts and has_poly:
        return "Top Secret with Polygraph"
    if has_ts:
        return "Top Secret"
    if re.search(r"\bsecret\b", text_lower) and not re.search(r"top\s*secret", text_lower):
        return "Secret"
    if re.search(r"public\s*trust|naci|moderate\s*risk", text_lower):
        return "Public Trust"
    if re.search(r"clearance\s*required|active\s*clearance|security\s*clearance\s*required", text_lower):
        return "Clearance Required (level unspecified)"

    return None


def read_job_posting(source: str) -> str:
    """Read a job posting from a file path or return the string as-is."""
    try:
        with open(source, "r", encoding="utf-8") as f:
            return f.read()
    except (FileNotFoundError, OSError):
        return source


def _extract_bullet_items(text: str) -> list[str]:
    """Pull individual requirement lines from bullet/numbered lists."""
    items = []
    for pattern in REQUIREMENT_LINE_PATTERNS[:2]:
        for match in re.finditer(pattern, text, re.MULTILINE):
            item = match.group(1).strip()
            if len(item) > 10:
                items.append(item)
    return items


def extract_requirements(text: str) -> dict[str, list[str]]:
    """Extract categorized requirements from job posting text.

    Returns a dict mapping category names to lists of matched requirement
    keywords/phrases found in the posting.
    """
    text_lower = text.lower()
    requirements: dict[str, list[str]] = {}

    for category, patterns in CATEGORY_SIGNALS.items():
        matches = set()
        for pattern in patterns:
            found = re.findall(pattern, text_lower)
            for f in found:
                # Clean up the match
                clean = f.strip().strip(".,;:()").strip()
                if clean and len(clean) >= 1:
                    matches.add(clean)
        if matches:
            requirements[category] = sorted(matches)

    # Extract security clearance requirement
    clearance = _extract_clearance(text)
    if clearance:
        requirements["Security Clearance"] = [clearance]

    # Also extract raw bullet-point requirements for context
    bullets = _extract_bullet_items(text)
    if bullets:
        requirements["Specific Requirements"] = bullets

    # Extract years-of-experience mentions specifically
    exp_matches = re.findall(
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?(?:experience|exp)",
        text_lower,
    )
    if exp_matches:
        max_years = max(int(y) for y in exp_matches)
        requirements.setdefault("Experience", [])
        requirements["Experience"].insert(0, f"{max_years}+ years required")

    return requirements

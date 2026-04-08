# Resume Screening App

A web-based tool that screens resumes against a job posting, scores applicants across requirement categories, and identifies the top and bottom candidates.

## Setup

```bash
cd "human resources"
pip install -r requirements.txt
```

## Running the App

```bash
python -m uvicorn app:app --host 100.87.230.4 --port 8000
```

Then open **http://100.87.230.4:8000** in your browser.

> **Note:** `100.87.230.4` is the Tailscale IP for this machine. Anyone on the same Tailscale network can access the app at this address. You can find your Tailscale IP by running `tailscale ip -4`.

## How to Use

1. **Paste or upload a job posting** on the left side
2. **Upload resume files** (PDF or TXT) on the right side
3. Click **Screen Resumes**
4. View the results: extracted requirements, scoring matrix, top/bottom 3 analysis
5. Click **Download Top 3 Contacts (CSV)** to save contact info for outreach

## What It Does

- **Extracts requirements** from the job posting into categories (languages, frameworks, cloud, databases, education, experience, soft skills, etc.)
- **Parses resumes** (PDF or text), extracting content and contact info (name, email, phone)
- **Scores each applicant** per category based on keyword matching
- **Screening matrix** shows every applicant's score across every category
- **Top 3 / Bottom 3** with written explanations of strengths and gaps
- **CSV export** of top 3 applicants' contact info

## Folder Structure

```
human resources/
├── app.py               # FastAPI backend
├── requirements.txt     # Python dependencies
├── README.md
├── static/
│   └── index.html       # Frontend (HTML/JS/CSS)
├── resumes/             # (optional) local resume storage
├── output/              # Generated CSV contacts file
└── screening/
    ├── extractor.py     # Job posting requirement extraction
    ├── parser.py        # Resume parsing + contact extraction
    ├── scorer.py        # Scoring engine
    └── reporter.py      # CSV export
```

## Supported File Formats

- **Job posting:** `.txt` file or pasted text
- **Resumes:** `.pdf`, `.txt`

#!/usr/bin/env python3
"""Resume Screening CLI — screen resumes against a job posting."""

import argparse
import glob
import os
import sys

from screening.extractor import extract_requirements, read_job_posting
from screening.parser import parse_resumes
from screening.scorer import score_all_resumes
from screening.reporter import (
    print_screening_matrix,
    print_rankings,
    save_top_contacts,
)


def main():
    parser = argparse.ArgumentParser(
        description="Screen resumes against a job posting and rank applicants.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Screen resumes in a folder against a job posting file
  python main.py --job job_posting.txt --resumes resumes/

  # Screen specific resume files
  python main.py --job job_posting.txt --resumes resume1.pdf resume2.txt

  # Paste the job posting directly
  python main.py --job-text "We need a Python developer with 5+ years..." --resumes resumes/

  # Specify output directory
  python main.py --job job_posting.txt --resumes resumes/ --output results/
        """,
    )

    job_group = parser.add_mutually_exclusive_group(required=True)
    job_group.add_argument(
        "--job",
        help="Path to a job posting file (.txt)",
    )
    job_group.add_argument(
        "--job-text",
        help="Job posting text (paste directly in quotes)",
    )

    parser.add_argument(
        "--resumes",
        nargs="+",
        required=True,
        help="Resume files (.pdf, .txt) or a directory containing them",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Output directory for results (default: output/)",
    )

    args = parser.parse_args()

    # --- 1. Read job posting ---
    print("\n[1/5] Reading job posting...")
    if args.job:
        job_text = read_job_posting(args.job)
        print(f"  Loaded from: {args.job}")
    else:
        job_text = args.job_text
        print(f"  Using pasted text ({len(job_text)} chars)")

    if not job_text or len(job_text.strip()) < 20:
        print("ERROR: Job posting is too short or empty.", file=sys.stderr)
        sys.exit(1)

    # --- 2. Extract requirements ---
    print("\n[2/5] Extracting requirements from job posting...")
    requirements = extract_requirements(job_text)

    if not requirements:
        print("WARNING: No requirements could be extracted. Check your job posting.")
        sys.exit(1)

    for category, items in requirements.items():
        print(f"  {category}: {len(items)} items found")

    # --- 3. Parse resumes ---
    print("\n[3/5] Parsing resumes...")
    resume_files = _resolve_resume_paths(args.resumes)

    if not resume_files:
        print("ERROR: No resume files found.", file=sys.stderr)
        sys.exit(1)

    print(f"  Found {len(resume_files)} resume(s)")
    resumes = parse_resumes(resume_files)

    if not resumes:
        print("ERROR: No resumes could be parsed.", file=sys.stderr)
        sys.exit(1)

    print(f"  Successfully parsed {len(resumes)} resume(s)")

    # --- 4. Score resumes ---
    print("\n[4/5] Scoring resumes against requirements...")
    results = score_all_resumes(resumes, requirements)

    # --- 5. Generate reports ---
    print("\n[5/5] Generating reports...")

    print_screening_matrix(results, requirements)
    print_rankings(results)

    contact_path = os.path.join(args.output, "top_applicants_contacts.csv")
    saved_path = save_top_contacts(results, contact_path)
    print(f"Top applicants' contact info saved to: {saved_path}")
    print()


def _resolve_resume_paths(paths: list[str]) -> list[str]:
    """Resolve a mix of file paths and directories into a flat list of files."""
    files = []
    for path in paths:
        if os.path.isdir(path):
            # Grab all PDFs and text files in the directory
            for ext in ("*.pdf", "*.txt", "*.text", "*.md"):
                files.extend(glob.glob(os.path.join(path, ext)))
        elif os.path.isfile(path):
            files.append(path)
        else:
            print(f"  WARNING: '{path}' not found, skipping.")
    return sorted(set(files))


if __name__ == "__main__":
    main()

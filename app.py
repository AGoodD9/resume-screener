"""Resume Screening Web App — Flask backend."""

import os
import shutil
import tempfile
import uuid

from flask import Flask, request, jsonify, send_file, send_from_directory

from screening.extractor import extract_requirements
from screening.parser import parse_resumes, parse_resume_text
from screening.scorer import score_all_resumes
from screening.reporter import save_top_contacts

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"))

app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit

os.makedirs("output", exist_ok=True)


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/screen", methods=["POST"])
def screen_resumes():
    """Accept a job posting + resumes, run screening, return results as JSON."""

    # --- Read job posting ---
    job_file = request.files.get("job_file")
    job_text = request.form.get("job_text", "")

    if job_file and job_file.filename:
        posting_text = job_file.read().decode("utf-8", errors="replace")
    elif job_text and job_text.strip():
        posting_text = job_text
    else:
        return jsonify({"error": "Please provide a job posting (paste text or upload a file)."}), 400

    if len(posting_text.strip()) < 20:
        return jsonify({"error": "Job posting is too short. Please provide more detail."}), 400

    # --- Extract requirements ---
    requirements = extract_requirements(posting_text)
    if not requirements:
        return jsonify({"error": "Could not extract any requirements from the job posting."}), 400

    # --- Save resumes to temp dir and parse ---
    tmp_dir = tempfile.mkdtemp()
    resume_paths = []
    try:
        resumes = request.files.getlist("resumes")
        for resume in resumes:
            if not resume.filename:
                continue
            safe_name = f"{uuid.uuid4().hex[:8]}_{resume.filename}"
            path = os.path.join(tmp_dir, safe_name)
            resume.save(path)
            resume_paths.append(path)

        has_pasted = any(t.strip() for t in request.form.getlist("resume_text"))
        if not resume_paths and not has_pasted:
            return jsonify({"error": "No resumes provided. Upload files or paste resume text."}), 400

        parsed = parse_resumes(resume_paths)

        # Handle pasted resume text entries
        pasted_resumes = request.form.getlist("resume_text")
        for i, text in enumerate(pasted_resumes):
            text = text.strip()
            if text:
                parsed.append(parse_resume_text(text, f"Pasted Resume {i + 1}"))

        if not parsed:
            return jsonify({"error": "No resumes were provided. Upload files or paste resume text."}), 400

        # --- Score ---
        results = score_all_resumes(parsed, requirements)

        # --- Save contacts CSV ---
        contact_path = os.path.join("output", "top_applicants_contacts.csv")
        save_top_contacts(results, contact_path)

        # --- Build response ---
        categories = list(requirements.keys())

        matrix = []
        for rank, r in enumerate(results, 1):
            row = {
                "rank": rank,
                "name": r["applicant"]["name"],
                "file": r["applicant"]["file"],
                "email": r["applicant"]["email"],
                "phone": r["applicant"]["phone"],
                "total": r["total_score"],
                "categories": {},
                "clearance": r.get("clearance"),
            }
            for cat in categories:
                if cat in r["scores"]:
                    s = r["scores"][cat]
                    row["categories"][cat] = {
                        "score": round(s["score"] * 100),
                        "matched": s["matched"],
                        "missed": s["missed"],
                    }
                else:
                    row["categories"][cat] = {"score": 0, "matched": [], "missed": []}
            matrix.append(row)

        # Top 3 and bottom 3
        total_count = len(results)
        top3 = _build_summaries(results[:min(3, total_count)], is_top=True)
        bottom3 = []
        if total_count > 3:
            bottom_start = max(3, total_count - 3)
            bottom3 = _build_summaries(results[bottom_start:], is_top=False)

        return jsonify({
            "requirements": {cat: items for cat, items in requirements.items()},
            "categories": categories,
            "matrix": matrix,
            "top3": top3,
            "bottom3": bottom3,
            "total_applicants": total_count,
        })
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.route("/api/contacts")
def download_contacts():
    """Download the top applicants contact CSV."""
    path = os.path.join("output", "top_applicants_contacts.csv")
    if not os.path.exists(path):
        return jsonify({"error": "No screening results yet. Run a screening first."}), 404
    return send_file(path, as_attachment=True, download_name="top_applicants_contacts.csv", mimetype="text/csv")


def _build_summaries(results: list[dict], is_top: bool) -> list[dict]:
    """Build explanation summaries for top/bottom applicants."""
    summaries = []
    for r in results:
        name = r["applicant"]["name"]
        score = r["total_score"]
        strengths = []
        gaps = []

        for cat, data in r["scores"].items():
            total_items = len(data["matched"]) + len(data["missed"])
            if data["score"] >= 0.6:
                strengths.append({
                    "category": cat,
                    "score": round(data["score"] * 100),
                    "matched": len(data["matched"]),
                    "total": total_items,
                })
            elif data["score"] < 0.4:
                gaps.append({
                    "category": cat,
                    "score": round(data["score"] * 100),
                    "matched": len(data["matched"]),
                    "total": total_items,
                    "missed_examples": data["missed"][:4],
                })

        if is_top:
            strong_names = [s["category"] for s in strengths[:3]]
            explanation = (
                f"{name} scored {score}% overall, showing strong alignment in "
                f"{', '.join(strong_names) if strong_names else 'several areas'}. "
                f"They matched well across {len(strengths)} of {len(r['scores'])} "
                f"requirement categories, making them a strong candidate to advance."
            )
        else:
            weak_names = [g["category"] for g in gaps[:3]]
            explanation = (
                f"{name} scored {score}% overall. "
                f"They showed gaps in {', '.join(weak_names) if weak_names else 'multiple areas'}, "
                f"covering only {len(strengths)} of {len(r['scores'])} categories adequately. "
                f"They may not meet the core requirements for this role."
            )

        summaries.append({
            "name": name,
            "score": score,
            "email": r["applicant"]["email"],
            "phone": r["applicant"]["phone"],
            "strengths": strengths,
            "gaps": gaps,
            "explanation": explanation,
            "clearance": r.get("clearance"),
        })

    return summaries


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

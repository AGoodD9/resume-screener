"""Generate screening reports: matrix, rankings, and contact export."""

import csv
import os

from tabulate import tabulate


def print_screening_matrix(results: list[dict], requirements: dict[str, list[str]]) -> None:
    """Print a table showing each applicant's score per requirement category."""
    categories = list(requirements.keys())

    headers = ["Rank", "Applicant"] + categories + ["TOTAL"]
    rows = []

    for rank, result in enumerate(results, 1):
        row = [rank, result["applicant"]["name"]]
        for cat in categories:
            if cat in result["scores"]:
                pct = int(result["scores"][cat]["score"] * 100)
                row.append(f"{pct}%")
            else:
                row.append("--")
        row.append(f"{result['total_score']}%")
        rows.append(row)

    print("\n" + "=" * 80)
    print("SCREENING MATRIX")
    print("=" * 80)
    print(tabulate(rows, headers=headers, tablefmt="grid"))
    print()


def print_rankings(results: list[dict]) -> None:
    """Print the top 3 and bottom 3 applicants with explanations."""
    total = len(results)

    print("=" * 80)
    print("TOP 3 APPLICANTS")
    print("=" * 80)

    top = results[:min(3, total)]
    for i, result in enumerate(top, 1):
        _print_applicant_summary(i, result, is_top=True)

    print("=" * 80)
    print("BOTTOM 3 APPLICANTS")
    print("=" * 80)

    if total <= 3:
        print("  (Not enough applicants to show a separate bottom 3)\n")
        return

    # Bottom 3 are the last 3, but skip any already in top 3
    bottom_start = max(3, total - 3)
    bottom = results[bottom_start:]
    for i, result in enumerate(bottom, bottom_start + 1):
        _print_applicant_summary(i, result, is_top=False)


def _print_applicant_summary(rank: int, result: dict, is_top: bool) -> None:
    """Print a detailed summary for one applicant."""
    name = result["applicant"]["name"]
    score = result["total_score"]

    print(f"\n  #{rank}: {name} -- Overall Score: {score}%")
    print(f"  {'-' * 50}")

    if is_top:
        # Highlight strengths
        strengths = []
        for cat, data in result["scores"].items():
            if data["score"] >= 0.6:
                strengths.append(
                    f"    + {cat}: matched {len(data['matched'])} of "
                    f"{len(data['matched']) + len(data['missed'])} items "
                    f"({int(data['score'] * 100)}%)"
                )
        if strengths:
            print("  STRENGTHS:")
            print("\n".join(strengths))

        # Note any gaps
        gaps = []
        for cat, data in result["scores"].items():
            if data["score"] < 0.4 and data["missed"]:
                gaps.append(f"    - {cat}: missing {', '.join(data['missed'][:3])}")
        if gaps:
            print("  GAPS TO DISCUSS:")
            print("\n".join(gaps))

        # Explanation
        strong_areas = [c for c, d in result["scores"].items() if d["score"] >= 0.6]
        print(f"\n  WHY THEY RANKED HERE: {name} scored {score}% overall, "
              f"showing strong alignment in {', '.join(strong_areas[:3]) if strong_areas else 'several areas'}. "
              f"They matched well across {len(strong_areas)} of {len(result['scores'])} "
              f"requirement categories, making them a strong candidate to advance.")
    else:
        # Highlight weaknesses
        weak = []
        for cat, data in result["scores"].items():
            if data["score"] < 0.5:
                weak.append(
                    f"    - {cat}: matched only {len(data['matched'])} of "
                    f"{len(data['matched']) + len(data['missed'])} items "
                    f"({int(data['score'] * 100)}%)"
                )
        if weak:
            print("  KEY GAPS:")
            print("\n".join(weak))

        # Note any strengths
        good = []
        for cat, data in result["scores"].items():
            if data["score"] >= 0.5:
                good.append(f"    + {cat} ({int(data['score'] * 100)}%)")
        if good:
            print("  NOTABLE STRENGTHS:")
            print("\n".join(good))

        weak_areas = [c for c, d in result["scores"].items() if d["score"] < 0.5]
        print(f"\n  WHY THEY RANKED HERE: {name} scored {score}% overall. "
              f"They showed gaps in {', '.join(weak_areas[:3]) if weak_areas else 'multiple areas'}, "
              f"covering only {len(result['scores']) - len(weak_areas)} of "
              f"{len(result['scores'])} categories adequately. "
              f"They may not meet the core requirements for this role.")

    print()


def save_top_contacts(results: list[dict], output_path: str) -> str:
    """Save the top 3 applicants' contact info to a CSV file.

    Returns the path to the saved file.
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    top = results[:min(3, len(results))]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Rank", "Name", "Email", "Phone", "Score", "Resume File"])
        for i, result in enumerate(top, 1):
            a = result["applicant"]
            writer.writerow([
                i,
                a["name"],
                a["email"] or "Not found",
                a["phone"] or "Not found",
                f"{result['total_score']}%",
                a["file"],
            ])

    return output_path

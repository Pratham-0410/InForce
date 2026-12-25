"""Check the notice catalogue, or download the PDFs it lists.

    python3 tools/catalogue.py check
    python3 tools/catalogue.py download

Uses only the Python standard library, so there is nothing to install.
"""

import hashlib
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "data" / "pdfs"


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text(encoding="utf-8"))


def find_problems(notices, revisions):
    """Return a list of plain-English problems. An empty list means all is well."""
    problems = []
    by_id = {}
    for notice in notices:
        if notice["id"] in by_id:
            problems.append(f"{notice['id']}: id is used twice")
        by_id[notice["id"]] = notice
        # Only official sources, so a wrong link can't slip into the dataset.
        url = urlparse(notice["url"])
        if url.scheme != "https" or url.hostname != "nta.ac.in":
            problems.append(f"{notice['id']}: url must start with https://nta.ac.in/")
        if date.fromisoformat(notice["issued"]) > date.fromisoformat(notice["uploaded"]):
            problems.append(f"{notice['id']}: uploaded before it was issued")

    for notice in notices:
        if "same_as" in notice and notice["same_as"] not in by_id:
            problems.append(f"{notice['id']}: same_as points to an unknown notice")

    history = {}
    for revision in revisions:
        newer, older = revision["newer"], revision["older"]
        unknown = [i for i in (newer, older) if i not in by_id]
        if unknown:
            problems.append(f"{newer} -> {older}: unknown notice {', '.join(unknown)}")
            continue
        # Uploads carry a time in the file name, which settles same-day notices.
        if by_id[newer]["url"].lower() <= by_id[older]["url"].lower():
            problems.append(f"{newer} -> {older}: the newer notice was not uploaded later")
        if not revision["changes"]:
            problems.append(f"{newer} -> {older}: no changes listed")
        for change in revision["changes"]:
            if change["before"] == change["after"]:
                problems.append(f"{newer} -> {older}: '{change['field']}' did not change")
            key = (change["exam"], change["field"])
            history.setdefault(key, []).append((by_id[newer]["url"].lower(), revision, change))

    # Each fact must form one unbroken chain. A gap means a missed notice or a
    # typing mistake, and either would give us a wrong "correct answer".
    for (exam, field), steps in history.items():
        steps.sort(key=lambda step: step[0])
        for (_, earlier, old), (_, later, new) in zip(steps, steps[1:]):
            if later["older"] != earlier["newer"]:
                problems.append(f"{exam}, {field}: {later['newer']} should replace {earlier['newer']}")
            if new["before"] != old["after"]:
                problems.append(
                    f"{exam}, {field}: {later['newer']} says it was '{new['before']}', "
                    f"but {earlier['newer']} set it to '{old['after']}'"
                )
    return problems


def check():
    notices, revisions = load("notices"), load("revisions")
    problems = find_problems(notices, revisions)
    for problem in problems:
        print("-", problem)
    if problems:
        return 1
    changes = sum(len(r["changes"]) for r in revisions)
    unnamed = sum(not r["names_older"] for r in revisions)
    print(f"All good: {len(notices)} notices, {len(revisions)} revisions, {changes} changed facts.")
    print(f"{sum(n['scanned'] for n in notices)} notices are scans with no usable text.")
    print(f"{unnamed} revisions never name the notice they replace.")
    return 0


def download():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0
    for notice in load("notices"):
        target = PDF_DIR / f"{notice['id']}.pdf"
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == notice["sha256"]:
            continue
        try:
            request = urllib.request.Request(notice["url"], headers={"User-Agent": "Mozilla/5.0"})
            content = urllib.request.urlopen(request, timeout=60).read()
        except OSError as error:
            print(f"- {notice['id']}: download failed ({error})")
            failed += 1
            continue
        # NTA can swap a file without changing its link. Don't save it quietly:
        # our recorded facts came from the original file.
        if hashlib.sha256(content).hexdigest() != notice["sha256"]:
            print(f"- {notice['id']}: the file on the NTA site has changed, so it was not saved")
            failed += 1
            continue
        target.write_bytes(content)
        print(f"  {notice['id']}")
        time.sleep(0.3)  # Be gentle with a public website.
    print("Some files are missing." if failed else f"All PDFs are in {PDF_DIR.relative_to(ROOT)}/")
    return 1 if failed else 0


if __name__ == "__main__":
    commands = {"check": check, "download": download}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    sys.exit(commands[sys.argv[1]]())

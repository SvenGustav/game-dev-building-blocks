#!/usr/bin/env python3
"""Validate the repository-link catalog in README.md. Offline, standard library only."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
CATEGORIES = [
    "Planning and game design",
    "Engines and frameworks",
    "Starter projects, samples, and complete games",
    "Architecture, ECS, and scripting",
    "Gameplay systems, physics, and AI",
    "Rendering, graphics, and shaders",
    "Art, animation, and 3D creation",
    "Levels, maps, and world building",
    "Asset pipelines and file formats",
    "Audio and music",
    "UI, input, accessibility, and localization",
    "Networking and multiplayer",
    "Persistence, backend, and live operations",
    "Testing, QA, and playtesting",
    "Debugging, profiling, and observability",
    "Build, CI, packaging, and release",
    "Publishing, distribution, and monetization",
    "Learning and reference implementations",
]
ENTRY = re.compile(r"^- \[([^\]]+)\]\((https://github\.com/[^)]+)\) — (.+)$")
REPO = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)$")
TOTAL = re.compile(r"^\*\*Repository links:\*\* (\d+) unique repositories", re.MULTILINE)


def validate(text: str) -> tuple[list[tuple[str, str]], dict[str, int], list[str]]:
    """Return ((owner/repo, description) entries, entries per category, errors)."""
    current = None
    entries: list[tuple[str, str]] = []
    seen: set[str] = set()
    counts = {category: 0 for category in CATEGORIES}
    errors: list[str] = []
    previous = ""
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            heading = line[3:].strip()
            current = heading if heading in counts else None
            previous = ""
            continue
        if current is None:
            if ENTRY.match(line):
                errors.append(f"line {number}: repository entry outside a catalog category")
            continue
        if not line.strip():
            continue
        match = ENTRY.match(line)
        if not match:
            errors.append(f"line {number}: malformed entry in {current}")
            continue
        name, url, description = match.groups()
        repo = REPO.match(url)
        if not repo:
            errors.append(f"line {number}: link is not a repository root URL: {url}")
        elif repo[1] != name:
            errors.append(f"line {number}: label {name} does not match its link {url}")
        if name.lower() in seen:
            errors.append(f"line {number}: duplicate repository: {name}")
        if name.lower() < previous:
            errors.append(f"line {number}: {name} is out of alphabetical order")
        if "…" in description:
            errors.append(f"line {number}: description of {name} is cut off")
        seen.add(name.lower())
        previous = name.lower()
        entries.append((name, description))
        counts[current] += 1
    empty = [category for category, count in counts.items() if not count]
    if empty:
        errors.append("empty categories: " + ", ".join(empty))
    total = TOTAL.search(text)
    if not total or int(total[1]) != len(seen):
        stated = total[1] if total else "no number"
        errors.append(f"the header states {stated}, but the list has {len(seen)} unique repositories")
    return entries, counts, errors


def main() -> int:
    entries, counts, errors = validate(README.read_text(encoding="utf-8"))
    if errors:
        print("Validation failed:")
        print("\n".join(f"- {error}" for error in errors[:40]))
        if len(errors) > 40:
            print(f"- and {len(errors) - 40} more")
        return 1
    print(f"Validated {len(entries)} unique GitHub repository links across {len(counts)} categories.")
    for category, count in counts.items():
        print(f"{count:>3}  {category}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

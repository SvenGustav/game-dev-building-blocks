#!/usr/bin/env python3
"""Compare every catalog entry with what GitHub reports now.

Finds repositories that are gone, renamed or archived, and listed languages and licenses
that have changed. Read-only. Needs the GitHub CLI, logged in: https://cli.github.com
"""

import json
import subprocess
import sys

from validate import README, validate

BATCH = 40
FIELDS = "nameWithOwner isArchived isEmpty primaryLanguage { name } licenseInfo { spdxId }"


def query(names: list[str]) -> str:
    parts = []
    for index, name in enumerate(names):
        owner, repo = name.split("/")
        parts.append(f"r{index}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{ {FIELDS} }}")
    return "query { " + " ".join(parts) + " }"


def fetch(names: list[str]) -> list[dict | None]:
    """One result per name, in order. None means GitHub has no public repository there."""
    # gh exits 1 when any repository in the batch is missing, and still prints the rest.
    result = subprocess.run(["gh", "api", "graphql", "-f", "query=" + query(names)],
                            capture_output=True, text=True, timeout=60)
    try:
        response = json.loads(result.stdout)
        errors = [e for e in response.get("errors", []) if e.get("type") != "NOT_FOUND"]
        if errors:
            raise ValueError(errors[0].get("message", "unknown error"))
        return [response["data"][f"r{index}"] for index in range(len(names))]
    except (ValueError, KeyError, TypeError) as error:
        sys.exit(f"GitHub did not answer the query: {result.stderr.strip() or error}")


def compare(name: str, description: str, repo: dict | None) -> list[str]:
    """Problems with one entry, given what GitHub reports for it."""
    if repo is None:
        return ["gone, or no longer public"]
    problems = []
    if repo["nameWithOwner"] != name:
        problems.append(f"is now {repo['nameWithOwner']}")
    if repo["isEmpty"]:
        problems.append("is empty")
    if repo["isArchived"] != description.startswith("[Archived]"):
        problems.append("is archived, not marked [Archived]" if repo["isArchived"]
                        else "is marked [Archived], but is not")
    language = (repo["primaryLanguage"] or {}).get("name")
    license_id = (repo["licenseInfo"] or {}).get("spdxId") or "license not detected"
    metadata = " · ".join([language, license_id] if language else [license_id])
    if not description.endswith(" · " + metadata):
        problems.append(f"metadata is now: {metadata}")
    return problems


def main() -> int:
    entries, _, _ = validate(README.read_text(encoding="utf-8"))
    failures = 0
    for start in range(0, len(entries), BATCH):
        batch = entries[start:start + BATCH]
        for (name, description), repo in zip(batch, fetch([name for name, _ in batch])):
            for problem in compare(name, description, repo):
                print(f"{name}: {problem}")
                failures += 1
    print(f"Checked {len(entries)} repositories, {failures} problems.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

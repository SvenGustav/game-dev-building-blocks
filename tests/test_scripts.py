"""Offline tests for the catalog scripts: python3 -m unittest discover tests"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from check_github import compare  # noqa: E402
from validate import CATEGORIES, README, validate  # noqa: E402


def entry(name: str, description: str = "Does a thing. · C · MIT") -> str:
    return f"- [{name}](https://github.com/{name}) — {description}"


def catalog(*lines: str, total: int | None = None) -> str:
    """A small valid catalog, with the given lines in the first category."""
    others = [f"## {category}\n\n{entry(f'z/filler-{number}')}\n"
              for number, category in enumerate(CATEGORIES[1:])]
    count = len(others) + len(lines) if total is None else total
    header = f"**Repository links:** {count} unique repositories  \n"
    return "\n".join([header, f"## {CATEGORIES[0]}\n", *lines, "", *others])


class Validate(unittest.TestCase):
    def assertProblem(self, expected: str, text: str) -> None:
        errors = validate(text)[2]
        self.assertTrue(any(expected in error for error in errors), errors)

    def test_accepts_a_good_catalog(self):
        entries, counts, errors = validate(catalog(entry("a/one"), entry("B/two")))
        self.assertEqual(errors, [])
        self.assertEqual(len(entries), sum(counts.values()))

    def test_accepts_the_real_catalog(self):
        self.assertEqual(validate(README.read_text(encoding="utf-8"))[2], [])

    def test_rejects_a_duplicate_with_other_casing(self):
        self.assertProblem("duplicate", catalog(entry("a/one"), entry("A/One")))

    def test_rejects_a_label_that_hides_another_link(self):
        self.assertProblem("does not match", catalog(
            "- [a/one](https://github.com/b/two) — Does a thing. · C · MIT"))

    def test_rejects_a_link_below_the_root(self):
        self.assertProblem("not a repository root", catalog(
            "- [a/one](https://github.com/a/one/tree/main) — Does a thing. · C · MIT"))

    def test_rejects_lines_that_are_not_entries(self):
        self.assertProblem("malformed", catalog("* [a/one](https://github.com/a/one) — Thing."))
        self.assertProblem("malformed", catalog("- [a/one](https://github.com/a/one)"))

    def test_rejects_wrong_order_and_cut_off_text(self):
        self.assertProblem("alphabetical", catalog(entry("b/two"), entry("a/one")))
        self.assertProblem("cut off", catalog(entry("a/one", "Does a… · C · MIT")))

    def test_rejects_a_stale_total(self):
        self.assertProblem("the header states 99", catalog(entry("a/one"), total=99))

    def test_rejects_an_empty_category(self):
        self.assertProblem("empty categories", catalog())


class Compare(unittest.TestCase):
    def repo(self, **changes) -> dict:
        return {"nameWithOwner": "a/one", "isArchived": False, "isEmpty": False,
                "primaryLanguage": {"name": "C"}, "licenseInfo": {"spdxId": "MIT"}} | changes

    def test_current_entry_has_no_problems(self):
        self.assertEqual(compare("a/one", "Thing. · C · MIT", self.repo()), [])
        self.assertEqual(compare("a/one", "Thing. · license not detected",
                                 self.repo(primaryLanguage=None, licenseInfo=None)), [])

    def test_reports_what_changed(self):
        text = "Thing. · C · MIT"
        self.assertIn("gone", compare("a/one", text, None)[0])
        self.assertIn("b/two", compare("a/one", text, self.repo(nameWithOwner="b/two"))[0])
        self.assertIn("archived", compare("a/one", text, self.repo(isArchived=True))[0])
        self.assertIn("but is not", compare("a/one", "[Archived] " + text, self.repo())[0])
        self.assertIn("C · GPL-3.0", compare("a/one", text,
                                             self.repo(licenseInfo={"spdxId": "GPL-3.0"}))[0])


if __name__ == "__main__":
    unittest.main()

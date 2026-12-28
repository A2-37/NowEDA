"""Add changed-file labels from the repository's trusted default branch."""

from fnmatch import fnmatchcase
import json
import os
from pathlib import Path

from scripts.label_issue import add_labels, list_repo_items


RULES_PATH = Path(__file__).resolve().parents[1] / ".github/pr-labels.json"


def label_pull_request(repository, pull_request, rules):
    number = int(pull_request["number"])
    existing = {label["name"].casefold() for label in pull_request["labels"]}
    paths = [file["filename"] for file in list_repo_items(repository, f"pulls/{number}/files")]
    labels = [
        label for label, patterns in rules.items()
        if label.casefold() not in existing and any(fnmatchcase(path, pattern) for pattern in patterns for path in paths)
    ]
    add_labels(repository, number, labels)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    rules = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    for pull_request in list_repo_items(repository, "pulls"):
        # The pulls endpoint lists open PRs by default.
        label_pull_request(repository, pull_request, rules)


if __name__ == "__main__":
    main()

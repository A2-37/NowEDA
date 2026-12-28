# Contributing to NowEDA

The [Code of Conduct](CODE_OF_CONDUCT.md) applies to all project spaces.

Use a pull request for changes to `main`. Keep each PR focused and describe
the change and why it matters. For a bug fix, include a small regression test
that exercises the normal entry point when the existing tests miss the bug.
For a new feature or behavior change, update the relevant example and docs.

Maintainers handle version bumps in separate release PRs and publish to PyPI.
PR CI checks that version changes come from the release maintainer.

## Your first pull request

Read the [Code of Conduct](CODE_OF_CONDUCT.md), then use the
[Quick Start](https://nowdatalab.github.io/NowEDA/quickstart/) to try the
package. Open a focused PR against `main` and complete the PR template.

Until your first PR merges, the daily Repository Health workflow welcomes you
once on your earliest open PR targeting `main`, including drafts. If you close
that PR without merging it, a new PR can receive its own welcome. The comment
links to this guide, the Code of Conduct, the PR checklist, and the Quick Start.
Reply with a short introduction if you’d like.

## Before requesting review

- **Summary** describes the change and why it matters.
- **Related issue** links a GitHub issue or says `None`. Use `Fixes #123` when
  the PR resolves that issue.
- **User impact** describes what users will notice, including any compatibility
  changes. Use `None` for an internal change.
- **Testing** lists the commands, manual checks, or CI checks you used. Explain
  any checks you could not run.
- **Documentation** names updated docs, examples, or notebooks, or explains why
  updates are unnecessary.
- **Changelog** uses `Status: Added` for a new bullet under `Unreleased` in
  [docs/changelog.md](docs/changelog.md). Changes to `noweda/` or package
  configuration require an entry. For maintenance-only changes outside the
  package, use `Status: Not needed` and explain why in `Reason:`.
- **AI assistance** answers `Used AI: Yes` or `Used AI: No`. If you used AI,
  name the tools and explain their role. Include the variant in the model
  label, as in `Models: GPT-6 Sol`. When several variants share a family,
  name the family once, as in `Models: GPT-6 Luna, Sol`. You can list other
  model families on separate `Models:` lines. If the tool only displays a
  base label, write that label followed by `(variant not shown)`. If the tool
  displays no model at all, write `model not disclosed`. Review and verify
  the changes you submit.

CI checks these fields on contributor pull requests, including release and
maintenance PRs. Maintainers review the accuracy of the descriptions,
changelog, testing summary, and AI disclosure.

If a field is missing, open the PR’s **Checks** tab and read the
**PR requirements** output. Edit the PR description and save it to rerun
that check.

## Automated dependency updates

Dependabot checks for Python and GitHub Actions updates weekly and opens focused
PRs with upstream release information when available. CI verifies that these
PRs come from GitHub's Dependabot account and only update existing dependency
versions. Dependency review and the full test matrix still run. A maintainer
reviews and merges each update.

## Example PR description

This example is for a documentation change without an associated issue. Use
your own testing results and AI disclosure in your PR.

```markdown
## Summary

Clarify where to put the CSV file used in the Quick Start.

## Related issue

None

## User impact

First-time users can see where to put their CSV before running the example.

## Testing

Ran `python -m mkdocs build --strict` and reviewed the Quick Start page.

## Documentation

Updated the CSV loading instructions in `docs/quickstart.md`.

## Changelog

Status: Not needed
Reason: Clarifies an existing example without changing the package.

## AI assistance

Used AI: No
```

## Run checks locally

Once per virtual environment, install the check dependencies with Python 3.11
or later.

```bash
python -m pip install -r requirements-checks.txt
```

From the repository root, run the local checks with one command.

```bash
python scripts/check_all.py
```

The command refreshes the badges, runs Ruff and the Python suite with coverage, builds the docs in
strict mode, and checks the demo in Chromium, Firefox, and WebKit. It also
checks the PyPI README, builds and validates the distributions, and runs the
CLI, notebook, and tutorial checks against the built wheel. Browser binaries
download on first use. On Linux, run `python -m playwright install --with-deps`
if system libraries are missing. Failed browser checks retain screenshots and
traces under `build/browser-check-results/`.

Two required checks protect `main`.

- **PR requirements** validates the checklist on every PR update, including
  changes to the description, labels, assignees, draft status, or reviewers.
  Fixing a missing field leaves the code tests running.
- **PR CI** tests the proposed code when a PR opens, reopens, receives commits,
  or changes its base branch. A new code run cancels the previous code run
  for that PR. Checks cover Ruff, the Linux test matrix, dependency review,
  documentation, browser tests, packaging, and the installed wheel on Windows.

The Windows and macOS jobs run the CLI, beginner playground and full tutorial
against the same built wheel. The Windows installation measurement stays
uncached. For changes limited to guides, images, Python tests, or selected
analysis modules, macOS runs in the nightly checks. Changes to dependencies,
packaging, versions, file handling, notebooks, or the executable beginner
tutorial still require macOS before merge. Unrecognized paths also require
macOS. The [file list](scripts/macos_scope.py) comes from the PR's base branch.

The browser demo runs in Chromium, Firefox, and WebKit on code runs,
releases, and nightly checks. One Linux job
publishes the Python coverage report in its Actions summary and saves it as an
artifact. Codecov uses that same report for an informational check on changed
lines in contributor PRs. Pushes to `main` supply the coverage baseline. The
Codecov upload runs separately from the required `PR CI` check.

## Repository health issues

The [Repository health workflow](.github/workflows/repository-health.yml)
runs daily. It checks the published docs, tutorials, charts, sample data, and
the four README badges. It installs the PyPI package in a fresh environment to
test HTML and JSON exports and audits its dependencies for published
advisories. Each night at 07:23 UTC it also builds `main`, tests the wheel on
Linux, Windows, and macOS, and checks the installed quick starts and tutorial
on Python 3.9, 3.10, and 3.12. A macOS failure gets its own issue when GitHub
makes job details available.

Manual documentation and package runs validate any selected branch.
Only `main` can deploy the docs or publish a package. When PyPI already
lists both expected distribution filenames, the release workflow skips
Windows, macOS and upload. A new release must pass all three platform checks.

If a release is incomplete, the workflow stops and lists missing files.
Verify the original build and its checks, upload only the missing artifacts
from that build, then rerun the workflow to confirm both files are present.

The workflow opens a `[Repo health]` issue for each failed check or public
advisory. An open issue covers repeat findings until it is closed. Failure
reports link to the exact job and list the runner labels and failed steps.
Recognized GitHub annotations add details such as a missing Python build or
the URL that failed a docs check. Advisory reports include the installed
NowEDA and dependency versions, the advisory link, and any fixed versions
listed by the audit. To run the checks manually, open
**Actions → Repository health → Run workflow**.

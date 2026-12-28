"""Exercise the pull request discovery step for the scheduled label sweep."""

import os
from pathlib import Path
import shutil
import subprocess
import textwrap

import pytest


WORKFLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/label-contributions.yml").read_text(
    encoding="utf-8"
)


def test_pr_labeler_runs_only_on_main_from_a_trusted_trigger():
    assert "\n  pull_request_target:" not in WORKFLOW
    assert "\n  schedule:" in WORKFLOW
    assert "\n  workflow_dispatch:" in WORKFLOW
    assert "\n  issues:\n    types: [opened]" in WORKFLOW
    pr_job = WORKFLOW.split("\n  pull-requests:\n", 1)[1]
    assert "github.ref == 'refs/heads/main'" in pr_job
    assert "github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'" in pr_job
    assert "if: steps.open-prs.outputs.numbers != ''" in pr_job
    assert "pr-number: ${{ steps.open-prs.outputs.numbers }}" in pr_job
    assert "sync-labels: false" in pr_job
    assert "actions/checkout" not in pr_job


@pytest.mark.skipif(not shutil.which("bash"), reason="The label workflow runs on Linux.")
@pytest.mark.parametrize("numbers,api_status", [("", 0), ("53", 0), ("53\n63\n200", 0), ("53", 1)])
def test_open_pull_request_discovery(tmp_path, numbers, api_status):
    selector = WORKFLOW.split("        id: open-prs\n", 1)[1]
    script = textwrap.dedent(selector.split("        run: |\n", 1)[1].split("      #", 1)[0])
    gh = tmp_path / "gh"
    gh.write_text(
        '#!/usr/bin/env bash\n'
        '[[ "$1 $2 $3 $4 $5" == "api --paginate repos/NowDataLab/NowEDA/pulls?state=open&per_page=100 --jq .[].number" ]] || exit 2\n'
        'printf "%s\n" "$TEST_PR_NUMBERS"\n'
        'exit "$TEST_API_STATUS"\n',
        encoding="utf-8",
    )
    gh.chmod(0o755)
    output = tmp_path / "github-output"
    env = dict(os.environ, GITHUB_REPOSITORY="NowDataLab/NowEDA", GITHUB_OUTPUT=str(output),
               TEST_PR_NUMBERS=numbers, TEST_API_STATUS=str(api_status),
               PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    run = subprocess.run(["bash", "-eo", "pipefail", "-c", script], env=env)
    assert run.returncode == api_status
    if numbers and not api_status:
        assert output.read_text() == f"numbers<<NOWEDA_PR_NUMBERS\n{numbers}\nNOWEDA_PR_NUMBERS\n"
    else:
        assert not output.exists()

import io
import json
from pathlib import Path
from urllib.error import HTTPError
from zipfile import ZipFile

import pytest

from scripts import check_release


WHEEL = "noweda-1.0-py3-none-any.whl"
SOURCE = "noweda-1.0.tar.gz"
WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_checked_artifacts(tmp_path):
    (tmp_path / SOURCE).touch()
    with ZipFile(tmp_path / WHEEL, "w") as archive:
        archive.writestr("noweda-1.0.dist-info/METADATA", "Name: noweda\nVersion: 1.0\n")
    assert check_release.checked_files(tmp_path, "1.0") == {WHEEL, SOURCE}
    with pytest.raises(ValueError, match="filenames"):
        check_release.checked_files(tmp_path, "1.1")


@pytest.mark.parametrize("files", [[], [SOURCE], [WHEEL], [SOURCE, "other.whl"], [WHEEL, SOURCE]])
def test_release_completeness(monkeypatch, files):
    data = {"urls": [{"filename": name} for name in files]}
    monkeypatch.setattr(check_release, "urlopen", lambda *a, **kw: io.StringIO(json.dumps(data)))
    missing = {SOURCE, WHEEL} - set(files)
    if missing:
        with pytest.raises(RuntimeError, match="only the missing files") as error:
            check_release.already_published("1.0", {SOURCE, WHEEL})
        assert all(name in str(error.value) for name in missing)
    else:
        assert check_release.already_published("1.0", {SOURCE, WHEEL})


@pytest.mark.parametrize("status", [404, 403, 429, 500])
def test_only_absent_releases_can_upload(monkeypatch, status):
    def fail(url, timeout):
        raise HTTPError(url, status, "failed", {}, None)
    monkeypatch.setattr(check_release, "urlopen", fail)
    if status == 404:
        assert not check_release.already_published("1.0", {SOURCE, WHEEL})
    else:
        with pytest.raises(HTTPError):
            check_release.already_published("1.0", {SOURCE, WHEEL})


@pytest.mark.parametrize("event,ref,deploy", [
    ("push", "refs/heads/main", True),
    ("workflow_dispatch", "refs/heads/main", True),
    ("workflow_dispatch", "refs/heads/feature", False),
    ("workflow_dispatch", "refs/tags/main", False),
])
@pytest.mark.parametrize("workflow,job", [("docs", "deploy"), ("publish", "publish")])
def test_production_branch_guard(workflow, job, event, ref, deploy):
    source = (WORKFLOWS / f"{workflow}.yml").read_text()
    checks, production = source.split(f"\n  {job}:\n")
    assert "  workflow_dispatch:" in checks and "branches: [main]" in checks
    assert "    if:" not in checks
    assert "contents: write" not in checks
    condition, = [line.strip()[4:] for line in production.splitlines() if line.startswith("    if: ")]
    if workflow == "publish":
        assert "check_pypi: ${{ github.ref == 'refs/heads/main' }}" in checks
        assert condition.startswith("needs.checks.outputs.publish == 'true' && ")
        condition = condition.split(" && ")[1]
    assert condition == "github.ref == 'refs/heads/main'"
    assert ((event == "workflow_dispatch" or ref == "refs/heads/main")
            and ref == condition.split("'")[1]) is deploy

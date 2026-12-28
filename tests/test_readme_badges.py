from pathlib import Path
import subprocess
from xml.etree import ElementTree

import pytest

from scripts import check_readme
from scripts.check_readme import (
    RAW_REPOSITORY, README_BADGES, REPOSITORY_FILES, check_asset_urls, check_badge_svg,
    check_readme_badges, check_required_images, use_public_links,
)


ROOT = Path(__file__).resolve().parents[1]
RELEASE_ASSET_ROOT = f"{REPOSITORY_FILES}{'a' * 40}/"


@pytest.fixture
def readme():
    return (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_badges_survive_pypi_url_rewriting(readme):
    check_readme_badges(readme)
    check_readme_badges(use_public_links(readme, RELEASE_ASSET_ROOT), RELEASE_ASSET_ROOT)


def test_pypi_readme_pins_both_themes_and_repository_downloads(readme):
    tracked = {
        path.relative_to(ROOT).as_posix()
        for directory in (ROOT / "docs/assets", ROOT / "examples")
        for path in directory.iterdir() if path.is_file()
    }
    prepared = use_public_links(readme, RELEASE_ASSET_ROOT)
    assert f"{RELEASE_ASSET_ROOT}docs/assets/noweda-wordmark-light.svg" in prepared
    assert f"{RELEASE_ASSET_ROOT}docs/assets/noweda-wordmark-dark.svg" in prepared
    assert f"{RELEASE_ASSET_ROOT}examples/customers.csv" in prepared
    assert f"{RELEASE_ASSET_ROOT}docs/assets/churn-chart-light.png" in prepared
    assert RAW_REPOSITORY not in prepared
    assert check_readme.DOWNLOADS_IMAGE in prepared
    check_asset_urls(prepared, "", RELEASE_ASSET_ROOT, tracked)
    markdown = use_public_links("![Logo](./docs/assets/noweda-wordmark-light.svg)", RELEASE_ASSET_ROOT)
    assert markdown == f"![Logo]({RELEASE_ASSET_ROOT}docs/assets/noweda-wordmark-light.svg)"


@pytest.mark.parametrize("reference", [
    f'<img src="{RAW_REPOSITORY}docs/assets/logo.svg">',
    '<img src="./docs/assets/logo.svg">',
    f'<source srcset="{RELEASE_ASSET_ROOT}docs/assets/logo.svg 1x, {RAW_REPOSITORY}docs/assets/logo.svg 2x">',
    '<img alt="Missing URL">',
    '<img src="https://nowdatalab.github.io/NowEDA/assets/logo.svg">',
])
def test_pypi_readme_rejects_images_without_release_links(reference):
    with pytest.raises(ValueError, match="must use the release commit"):
        check_asset_urls(reference, "", RELEASE_ASSET_ROOT, {"docs/assets/logo.svg"})


def test_pypi_readme_rejects_mutable_images_from_rendered_markdown():
    with pytest.raises(ValueError, match="must use the release commit"):
        check_asset_urls(
            "![Logo][logo]", f'<img src="{RAW_REPOSITORY}docs/assets/logo.svg">',
            RELEASE_ASSET_ROOT, {"docs/assets/logo.svg"},
        )


def test_pypi_pins_every_candidate_in_a_responsive_image():
    source = '<source srcset="./docs/assets/logo.svg 1x, docs/assets/logo-2x.svg 2x">'
    prepared = use_public_links(source, RELEASE_ASSET_ROOT)
    assert prepared == (
        f'<source srcset="{RELEASE_ASSET_ROOT}docs/assets/logo.svg 1x, '
        f'{RELEASE_ASSET_ROOT}docs/assets/logo-2x.svg 2x">'
    )
    check_asset_urls(prepared, "", RELEASE_ASSET_ROOT, {"docs/assets/logo.svg", "docs/assets/logo-2x.svg"})


def test_required_logo_must_be_in_rendered_images_even_if_it_appears_in_source():
    tracked = {f"docs/assets/{name}" for name in check_readme.README_IMAGES}
    source = "".join(f'<img src="{RELEASE_ASSET_ROOT}{name}">' for name in sorted(tracked))
    fallback = f"{RELEASE_ASSET_ROOT}docs/assets/noweda-wordmark-fallback.svg"
    all_images = check_asset_urls(source, source, RELEASE_ASSET_ROOT, tracked)
    check_required_images(all_images, RELEASE_ASSET_ROOT)

    stripped = source.replace(f'<img src="{fallback}">', f'<a href="{fallback}">Logo link</a>')
    remaining = check_asset_urls(source, stripped, RELEASE_ASSET_ROOT, tracked)
    with pytest.raises(ValueError, match="Missing required PyPI README images: noweda-wordmark-fallback.svg"):
        check_required_images(remaining, RELEASE_ASSET_ROOT)


def test_release_links_survive_deleting_an_asset_from_main(tmp_path, monkeypatch):
    def git(*args):
        return subprocess.check_output(
            [
                "git", "-c", "commit.gpgsign=false", "-c", "user.name=NowEDA tests",
                "-c", "user.email=test@example.com", *args,
            ],
            cwd=tmp_path, text=True,
        ).strip()

    git("init", "-q")
    (tmp_path / "logo.svg").write_text("<svg/>", encoding="utf-8")
    git("add", "logo.svg")
    git("commit", "-qm", "Release with a logo")
    monkeypatch.setattr(check_readme, "ROOT", tmp_path)
    release_root, release_files = check_readme.release_assets()
    released_commit = git("rev-parse", "HEAD")
    assert release_root == f"{REPOSITORY_FILES}{released_commit}/"

    published = f'<img src="{release_root}logo.svg">'
    git("rm", "-q", "logo.svg")
    git("commit", "-qm", "Remove old logo")
    current_root, current_files = check_readme.release_assets()
    check_asset_urls(published, "", release_root, release_files)
    assert git("show", f"{released_commit}:logo.svg") == "<svg/>"
    with pytest.raises(ValueError, match="missing from the release commit"):
        check_asset_urls(f'<img src="{current_root}logo.svg">', "", current_root, current_files)


@pytest.mark.parametrize("badge", README_BADGES, ids=[badge[0] for badge in README_BADGES])
@pytest.mark.parametrize(("attribute", "message"), [
    ("src", "Invalid image"),
    ("href", "Invalid link"),
    ("alt", "Invalid alternative text"),
])
def test_readme_check_rejects_bad_badge_fields(readme, badge, attribute, message):
    label, src, href, alt = badge
    values = {"src": src, "href": href, "alt": alt}
    correct = f'{attribute}="{values[attribute]}"'
    prepared = use_public_links(readme)
    assert correct in prepared
    with pytest.raises(AssertionError, match=message):
        check_readme_badges(prepared.replace(correct, f'{attribute}="invalid-{label}"', 1))


def test_readme_check_rejects_reordered_badges(readme):
    lines = readme.splitlines()
    downloads = next(i for i, line in enumerate(lines) if "/pepy/dt/noweda" in line)
    python = next(i for i, line in enumerate(lines) if "python-versions.svg" in line)
    lines[downloads], lines[python] = lines[python], lines[downloads]
    with pytest.raises(AssertionError, match="position for the downloads badge"):
        check_readme_badges("\n".join(lines))


@pytest.mark.parametrize("total", ["0", "11k", "1.2M"])
def test_downloads_svg_accepts_numeric_totals(total):
    check_badge_svg(
        "downloads",
        f'<svg xmlns="http://www.w3.org/2000/svg" aria-label="downloads: {total}">'
        f'<path fill="#7858b2"/><text>downloads</text><text>{total}</text></svg>'
    )


@pytest.mark.parametrize(("total", "color", "message"), [
    ("invalid", "#7858b2", "numeric total"),
    ("11k", "#007ec6", "lavender"),
])
def test_downloads_svg_rejects_a_service_error_or_wrong_color(total, color, message):
    with pytest.raises(AssertionError, match=message):
        check_badge_svg(
            "downloads",
            f'<svg xmlns="http://www.w3.org/2000/svg" aria-label="downloads: {total}">'
            f'<path fill="{color}"/><text>downloads</text><text>{total}</text></svg>'
        )


@pytest.mark.parametrize(("label", "filename"), [
    ("pypi version", "pypi-version.svg"),
    ("python", "python-versions.svg"),
    ("license", "package-license.svg"),
])
def test_metadata_svg_check_requires_the_expected_badge_and_value(label, filename):
    check_badge_svg(label, (ROOT / "docs/assets" / filename).read_bytes())
    with pytest.raises(AssertionError, match=f"Missing value on the {label} badge"):
        check_badge_svg(label, f'<svg xmlns="http://www.w3.org/2000/svg"><title>{label}</title></svg>')


@pytest.mark.parametrize(("label", "value"), [
    ("pypi version", "0.3.6"), ("python", "3.8 - 3.13"), ("license", "MIT"), ("downloads", "11k"),
])
def test_svg_check_rejects_values_that_exist_only_in_metadata(label, value):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" aria-label="{label}: {value}">'
        f'<title>{label} {value}</title><path fill="#7858b2"/></svg>'
    )
    with pytest.raises(AssertionError, match="must display"):
        check_badge_svg(label, svg)


def test_python_version_badge_uses_blue():
    badge = ElementTree.parse(ROOT / "docs/assets/python-versions.svg").getroot()
    assert any(element.get("fill") == "#0079bd" for element in badge.iter())

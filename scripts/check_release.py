"""Fail closed on an incomplete release before any upload is attempted."""
from email.parser import BytesParser
import json
import os
from pathlib import Path
import runpy
from urllib.error import HTTPError
from urllib.request import urlopen
from zipfile import ZipFile


def checked_files(dist, version):
    wheel, = dist.glob("*.whl")
    source, = dist.glob("*.tar.gz")
    if not wheel.name.startswith(f"noweda-{version}-") or source.name != f"noweda-{version}.tar.gz":
        raise ValueError(f"Distribution filenames do not match NowEDA {version}.")
    with ZipFile(wheel) as archive:
        metadata, = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        message = BytesParser().parsebytes(archive.read(metadata))
        if message["Version"] != version or (message["Name"] or "").lower() != "noweda":
            raise ValueError(f"Wheel metadata does not match NowEDA {version}.")
    return {wheel.name, source.name}


def already_published(version, expected):
    try:
        with urlopen(f"https://pypi.org/pypi/noweda/{version}/json", timeout=20) as response:
            release = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            return False
        raise

    missing = expected - {file["filename"] for file in release["urls"]}
    if missing:
        raise RuntimeError(
            f"Incomplete PyPI release {version}. Missing {', '.join(sorted(missing))}. "
            "Automatic upload stopped. Verify the original release artifacts and upload "
            "only the missing files from that build, then rerun the workflow."
        )
    return True


if __name__ == "__main__":
    version = runpy.run_path("noweda/_version.py")["__version__"]
    published = already_published(version, checked_files(Path("dist"), version))
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as handle:
        print(f"published={str(published).lower()}", file=handle)

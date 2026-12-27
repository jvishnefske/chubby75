"""The CI install lists stay in step with uv.lock (the source of truth for pins)."""

import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _lock_packages():
    with (ROOT / "uv.lock").open("rb") as fh:
        return tomllib.load(fh)["package"]


def _sdist_list():
    lines = (ROOT / ".github" / "litex-sdists.txt").read_text().splitlines()
    return {tuple(line.split()) for line in lines if line and not line.startswith("#")}


def test_sdist_list_matches_lock():
    expected = {
        (pkg["sdist"]["url"], pkg["sdist"]["hash"].removeprefix("sha256:"))
        for pkg in _lock_packages()
        if "sdist" in pkg and not pkg.get("wheels") and "source" in pkg and "registry" in pkg["source"]
    }
    assert _sdist_list() == expected


def test_requirements_pin_every_other_locked_package():
    with_wheels = {pkg["name"] for pkg in _lock_packages() if pkg.get("wheels")}
    text = (ROOT / ".github" / "requirements-ci.txt").read_text()
    pinned = {
        line.split("==")[0].split(";")[0].strip()
        for line in text.splitlines()
        if line and not line[0].isspace() and not line.startswith("#")
    }
    assert pinned == with_wheels

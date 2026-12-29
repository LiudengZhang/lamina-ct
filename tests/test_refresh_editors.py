"""Catch a stale editor before a release without re-downloading the full scan."""

from zipfile import ZipFile

import pytest

from benchmark import refresh_editors as kits


@pytest.mark.parametrize("name", kits.EDITORS)
def test_shipped_editors_match_source(name):
    assert kits.refresh(kits.EXAMPLES / name), (
        f"{name} is stale, run python -m benchmark.refresh_editors --out work/rebuilt"
    )


def test_refresh_preserves_case_and_assets_and_never_overwrites(tmp_path):
    path = tmp_path / "gap_893.zip"
    page = kits.EDITORS[path.name]
    with ZipFile(kits.EXAMPLES / path.name) as z:
        current = z.read(page)
    with ZipFile(path, "x") as z:
        z.writestr(page, b"<!-- old template -->" + current)
        z.writestr("README.txt", b"retain me")
    assert not kits.refresh(path)
    out = tmp_path / "rebuilt"
    out.mkdir()
    target = out / path.name
    assert not kits.refresh(path, target)
    assert kits.refresh(target)
    with ZipFile(target) as z:
        assert z.read(page) == current
        assert z.read("README.txt") == b"retain me"
    with pytest.raises(FileExistsError):
        kits.refresh(path, target)


def test_reject_changed_panel():
    with pytest.raises(ValueError, match="geometry"):
        kits.read_data(b'const data={"id":"edited","h":10};')

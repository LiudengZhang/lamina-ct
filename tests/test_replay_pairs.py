"""Exercise the public example from a different working directory."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from benchmark import replay_pairs


def test_offline_example(tmp_path):
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    env["PYTHONPATH"] = str(Path(__file__).resolve().parents[1])
    cmd = [sys.executable, "-m", "benchmark.replay_pairs", "--out", "blends"]
    result = subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    assert "Blend beats PF_CT on 16/22" in result.stdout
    assert "Blend beats Adaptive on 15/22" in result.stdout
    assert len(list((tmp_path / "blends").glob("*.tifxyz/x.tif"))) == 22


def test_wrong_revision(tmp_path, monkeypatch):
    monkeypatch.setattr(replay_pairs, "PACK_SHA256", "0" * 64)
    with pytest.raises(ValueError, match="matching"):
        replay_pairs.run(tmp_path, tmp_path / "out")
    assert not list(tmp_path.iterdir())


def test_preserve_existing_folder(tmp_path):
    base = tmp_path / "existing"
    base.mkdir()
    (base / "keep").write_text("original")
    with pytest.raises(FileExistsError):
        replay_pairs.run(tmp_path, base)
    assert list(base.iterdir()) == [base / "keep"]
    assert (base / "keep").read_text() == "original"

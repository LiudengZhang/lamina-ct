"""Build a small installable source archive without CT, meshes or benchmark data."""

import argparse
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def files(root=ROOT):
    for name in ("LICENSE", "START.md", "pyproject.toml", "requirements.txt"):
        yield name, (root / name).read_bytes()
    for path in sorted((root / "lamina").iterdir()):
        if path.suffix in (".py", ".js", ".html") and path.is_file():
            yield "lamina/" + path.name, path.read_bytes()


def package(out, root=ROOT):
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"]["version"]
    stem = f"lamina-ct-{version}"
    out.mkdir(parents=True, exist_ok=True)
    path = out / (stem + ".zip")
    with ZipFile(path, "x") as z:
        for name, raw in files(root):
            z.writestr(ZipInfo(stem + "/" + name), raw, compress_type=ZIP_DEFLATED)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print(package(parser.parse_args().out))

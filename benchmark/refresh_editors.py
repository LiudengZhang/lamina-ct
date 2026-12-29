"""Check bundled editors against source or rebuild them from their own CT samples."""

import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from lamina.panel import fingerprint, render

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
EDITORS = {
    "visible_w057.zip": "visible_w057.html",
    "depth_w057.zip": "w057.html",
    "depth_w058.zip": "w058.html",
    "gap_893.zip": "gap_893.html",
    "gap_1158.zip": "gap_1158.html",
    "PHerc0814.zip": "Lamina_PHerc0814.html",
}


def read_data(html):
    _, marker, tail = html.decode("utf8").partition("const data=")
    if not marker:
        raise ValueError("Missing embedded panel")
    data = json.JSONDecoder().raw_decode(tail)[0]
    if not isinstance(data, dict) or data.get("id") != fingerprint(data):
        raise ValueError("Panel geometry or parameters have changed")
    return data


def refresh(archive, dest=None):
    """Use the existing case data and change only the editor around it."""
    page = EDITORS[archive.name]
    with ZipFile(archive) as src:
        names = src.namelist()
        if (
            len(set(names)) != len(names)
            or page not in names
            or any(
                n.startswith("/") or ".." in n.split("/") or "\\" in n or ":" in n
                for n in names
            )
        ):
            raise ValueError("Unexpected editor archive layout")
        old = src.read(page)
        data = read_data(old)
        new = render(data).encode("utf8")
        if read_data(new) != data:
            raise ValueError("The editor refresh changed embedded data")
        if dest is not None:
            with ZipFile(dest, "x") as out:
                for name in names:
                    content = new if name == page else src.read(name)
                    out.writestr(ZipInfo(name), content, compress_type=ZIP_DEFLATED)
            with ZipFile(dest) as check:
                if check.namelist() != names or any(
                    check.read(name) != (new if name == page else src.read(name))
                    for name in names
                ):
                    raise ValueError("Editor archive failed readback")
        elif src.testzip() is not None:
            raise ValueError("Corrupt example archive")
    return old == new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kits", type=Path, default=EXAMPLES)
    parser.add_argument(
        "--out", type=Path, help="Rebuild all kits into a new directory"
    )
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
    stale = []
    for name in EDITORS:
        current = refresh(args.kits / name, args.out / name if args.out else None)
        if not current:
            stale.append(name)
        print(name, "current" if current else "rebuilt" if args.out else "outdated")
    if stale and not args.out:
        parser.error("Refresh outdated examples with --out and check the new copies")


if __name__ == "__main__":
    main()

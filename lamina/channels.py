"""Carry a user-selected grid annotation through a full-size tifxyz export."""

import shutil
import sys

import tifffile


def add_ink_option(parser, source="--sheet"):
    parser.add_argument(
        "--keep-ink",
        action="store_true",
        help=f"Copy a grid-aligned ink.tif annotation from {source} unchanged. "
        "Check labels over the edited area before reuse.",
    )


def check_ink(path, shape):
    """Check layout without decoding a potentially large image or reading other files."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("--keep-ink needs a regular ink.tif file, not a symlink")
    with tifffile.TiffFile(path) as tif:
        if len(tif.pages) != 1:
            raise ValueError("Expected one ink.tif image")
        page = tif.pages[0]
        orientation = page.tags.get("Orientation")
        if (
            page.subifds
            or page.samplesperpixel != 1
            or page.photometric not in (0, 1)
            or page.dtype is None
            or page.dtype.kind != "u"
            or page.bitspersample not in (8, 16)
            or (orientation is not None and orientation.value != 1)
            or len(page.shape) != 2
            or any(n < d or n % d for n, d in zip(page.shape, shape, strict=True))
        ):
            raise ValueError(
                "Expected top-left grayscale uint8 or uint16 ink.tif with "
                "a whole number of pixels per mesh cell on each axis"
            )
        size = path.stat().st_size
        if any(
            offset <= 0 or count <= 0 or offset + count > size
            for offset, count in zip(page.dataoffsets, page.databytecounts, strict=True)
        ):
            raise ValueError("Missing or truncated ink.tif pixel data")


def export_channels(source, dest, shape, meta, keep_ink):
    """Only called for an unchanged chart layout. Modify the output metadata copy."""
    extra = set()
    if source is not None:
        extra = {
            p.name for p in source.iterdir() if p.suffix.lower() in (".tif", ".tiff")
        } - {"x.tif", "y.tif", "z.tif", "mask.tif"}
    if "inpaint_support" in meta or "inpaint_support.tif" in extra:
        # VC3D support values describe the old geometry, including its fill mask.
        meta["inpaint_support"] = {
            "status": "not_scored",
            "reason": "Lamina did not evaluate VC3D inpaint support on this output",
        }
    if keep_ink:
        if source is None or "ink.tif" not in extra:
            raise ValueError("--keep-ink needs ink.tif on the input mesh")
        ink = source / "ink.tif"
        check_ink(ink, shape)
        shutil.copyfile(ink, dest / "ink.tif", follow_symlinks=False)
        if (dest / "ink.tif").is_symlink():
            raise ValueError("ink.tif changed during export")
        extra.remove("ink.tif")
        print(
            "Copied ink.tif unchanged. Recheck labels over the edited area.",
            file=sys.stderr,
        )
    if extra:
        names = ", ".join(repr(name) for name in sorted(extra))
        print(f"Additional TIFFs left on the input only: {names}", file=sys.stderr)

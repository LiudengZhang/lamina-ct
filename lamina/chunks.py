"""Report absent chunks on actual Zarr v2 CT reads, without scanning the volume."""

import json
import sys
from pathlib import Path

import zarr
from zarr.storage import KVStore, normalize_store_arg


def add_chunk_option(parser):
    parser.add_argument(
        "--require-chunks",
        action="store_true",
        help="Stop on any absent CT chunk in a requested block. Omit for intentionally sparse Zarr stores.",
    )


class _CTChunks(KVStore):
    """Wrap only the chunk store, leaving metadata and fill handling to Zarr."""

    def __init__(self, store, strict):
        super().__init__(store)
        self.store = store
        self.strict = strict
        self.has_fill = True
        self.reported = False

    def getitems(self, keys, *, contexts):
        keys = tuple(keys)
        found = self.store.getitems(keys, contexts=contexts)
        if not self.reported:
            missing = [key for key in keys if key not in found]
            if missing:
                message = (
                    f"Missing CT chunks in this read: {len(missing)}/{len(keys)} "
                    f"(first key {missing[0]}). Check the cache or confirm intentional sparse storage."
                )
                if not self.has_fill:
                    raise ValueError(message + " The array has no defined fill value.")
                if self.strict:
                    raise ValueError(message)
                print(
                    f"Warning: {message} Continuing with Zarr fill values. "
                    "Use --require-chunks for a dense scan.",
                    file=sys.stderr,
                )
                self.reported = True
        return found


def open_ct(args):
    path = Path(args.volume)
    if not path.exists():
        raise ValueError(f"CT path does not exist: {path}")
    store = normalize_store_arg(str(path), mode="r")
    if ".zarray" not in store:
        if (
            "zarr.json" in store
            and json.loads(store["zarr.json"]).get("zarr_format") == 3
        ):
            raise ValueError(f"{path} uses Zarr v3. Only Zarr v2 arrays are supported.")
        if ".zgroup" in store:
            raise ValueError(
                f"{path} is a Zarr group. Select a concrete array such as "
                f"{path}/0 and match --level to the selected resolution."
            )
        raise ValueError(f"No Zarr v2 array metadata (.zarray) at {path}")
    chunks = _CTChunks(store, getattr(args, "require_chunks", False))
    volume = zarr.open_array(store, mode="r", chunk_store=chunks)
    chunks.has_fill = volume.fill_value is not None
    return volume

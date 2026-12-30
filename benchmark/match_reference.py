"""Extract the small enclosed holes from the published PHerc0139 comparison.

Run `python -m benchmark.match_reference PATH_TO_SOLVERS` to verify the ledger.
Use `--out NEW_PATH` to save another copy. No model inference is performed.
"""

import argparse
import hashlib
import json
from pathlib import Path

from .harness import KEYS, URL

REFERENCE = Path(__file__).with_suffix(".json")
SOURCES = {
    "subset80.txt": "600be798535c47484b4af24cf84fa8adefbd3fca8f3cf1c7f3719dc10770fba3",
    "scores.jsonl": "672d7cfa2ed2f901eb02900b28cedb633bb32480418670e2d4c6bad46d15261e",
    "scores_recto.jsonl": "015d9f705b9c5ef55e326b1eda9cb881d36801b45aca792e1878fd7629675c4a",
}
METHODS = {"scores.jsonl": ("E", "G", "S5", "GF4CmedK"), "scores_recto.jsonl": ("RF",)}


def _lines(root, file):
    data = (root / "docs/results" / file).read_text(encoding="utf-8")
    if hashlib.sha256(data.encode()).hexdigest() != SOURCES[file]:
        raise ValueError(f"Unexpected {file} contents. Check the upstream revision.")
    return data.splitlines()


def extract(root, *, sizes=(40, 80), expected=12):
    """Join independent score files by case name after checking both manifests."""
    root = Path(root)
    panel = [
        line.split()[1]
        for line in _lines(root, "subset80.txt")
        if line and not line.startswith("#")
    ]
    if len(set(panel)) != 80 or len(panel) != 80:
        raise ValueError("Expected 80 distinct upstream cases")
    refs = {}
    for file, methods in METHODS.items():
        seen = set()
        for number, line in enumerate(_lines(root, file), 1):
            entry = json.loads(line)
            case = entry["case"]
            name = case["name"]
            if name in seen:
                raise ValueError(f"Duplicate {name} in {file}")
            seen.add(name)
            design = case["case"]
            if (
                case["kind"] != "fill"
                or design["layout"] != "ring"
                or design["size"] not in sizes
            ):
                continue
            del case["methods"]
            record = refs.setdefault(name, {"case": case})
            if case != record["case"] or case["target_cells"] != design["size"] ** 2:
                raise ValueError(f"Inconsistent geometry for {name}")
            for key in methods:
                row = {k: entry["methods"][key][k] for k in KEYS}
                if row["cells"] != case["target_cells"]:
                    raise ValueError(f"Scored area mismatch for {name} {key}")
                row["source"] = f"{URL}/docs/results/{file}#L{number}"
                record[key] = row
        if seen != set(panel):
            raise ValueError(f"Panel mismatch in {file}")
    if len(refs) != expected:
        raise ValueError(f"Expected all {expected} requested enclosed holes")
    return {name: refs[name] for name in panel if name in refs}


def load():
    """Return the bundled comparisons keyed by the upstream case name."""
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    refs = extract(args.upstream)
    if args.out:
        with args.out.open("x", encoding="utf-8") as fp:
            fp.write(json.dumps(refs, indent=2) + "\n")
    elif refs != load():
        raise ValueError("Bundled small-hole scores differ from upstream")
    for method in ("E", "G", "S5", "GF4CmedK", "RF"):
        scores = [row[method] for row in refs.values()]
        failed = sum(row["wrong_sheet"] > 0.10 for row in scores)
        mean = 100 * sum(row["score"] for row in scores) / len(scores)
        print(f"{method:9} mean {mean:.3f}, failures {failed}/{len(scores)}")


if __name__ == "__main__":
    main()

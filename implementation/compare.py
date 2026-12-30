"""Compare a learner build with ../project by files, tests, and MixedBatch-50 benchmark."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SKIP_DIRS = {".venv", "runs", "__pycache__", ".git", "pdfs"}
SKIP_FILES = {".env", ".DS_Store"}


def _norm_lines(path: Path) -> list[str]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    return [line.rstrip() for line in text.split("\n") if line.strip()]


def _text_files(root: Path) -> set[str]:
    out = set()
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if p.is_file() and not SKIP_DIRS.intersection(rel.parts) and p.name not in SKIP_FILES and p.suffix != ".pdf":
            out.add(rel.as_posix())
    return out


def _run_bench(root: Path, out_dir: Path) -> tuple[bool, dict]:
    t = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=root, capture_output=True, text=True, timeout=300)
    b = subprocess.run([sys.executable, "-m", "docai.benchmark", "--out", str(out_dir)], cwd=root, capture_output=True, text=True, timeout=300)
    rep = json.loads((out_dir / "report.json").read_text(encoding="utf-8")) if (out_dir / "report.json").is_file() else {}
    return (t.returncode == 0 and b.returncode == 0), rep


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--implemented", type=Path, default=Path.cwd())
    parser.add_argument("--reference", type=Path, default=HERE.parent / "project")
    args = parser.parse_args()
    mine, ref = args.implemented.resolve(), args.reference.resolve()
    if mine == ref:
        parser.exit(2, "Implemented and reference directories are the same.\n")

    ref_files, my_files = _text_files(ref), _text_files(mine)
    same = 0
    for name in sorted(ref_files):
        if name not in my_files:
            print(f"[MISS] {name}")
        elif _norm_lines(mine / name) == _norm_lines(ref / name):
            same += 1
        else:
            print(f"[DIFF] {name}")
    print(f"Files matched: {same}/{len(ref_files)}")

    with tempfile.TemporaryDirectory() as tmp:
        ok_m, rep_m = _run_bench(mine, Path(tmp) / "mine")
        ok_r, rep_r = _run_bench(ref, Path(tmp) / "ref")
    if not (ok_m and ok_r):
        print("[FAIL] Test or benchmark command failed.")
        sys.exit(1)
    digests_ok = rep_m["digests"] == rep_r["digests"]
    metrics_ok = rep_m["variants"] == rep_r["variants"]
    print(f"Digests match: {digests_ok}")
    print(f"Metrics match: {metrics_ok}")
    print(f"Rubric passed: {sum(1 for c in rep_m['capstone_rubric'] if c['passed'])}/7")
    sys.exit(0 if (same == len(ref_files) and digests_ok and metrics_ok) else 1)


if __name__ == "__main__":
    main()

"""Check implementation/learner-docai against ../project stage by stage."""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "project"
STAGES = {
    1: (".gitignore", ".env.example", "requirements.txt", "docai/__init__.py", "docai/multilingual.py", "docai/dataset.py", "docai/failures.py", "data/manifest.json"),
    2: ("docai/engines.py", "docai/tables.py"),
    3: ("docai/schemas.py", "docai/evidence.py", "AGENTS.md", "skills/review-extraction-trace/SKILL.md"),
    4: ("docai/validate.py", "docai/review.py"),
    5: ("data/matching_rules.md", "data/language_samples.json", "docai/metrics.py"),
    6: ("data/question_bank.json", "docai/pipeline.py", "docai/benchmark.py", "tests/test_docai.py"),
}
OK, BAD = "[ OK ]", "[FAIL]"


def normalized(path: Path) -> list[str]:
    text = path.read_bytes().decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    return [line.rstrip() for line in text.rstrip("\n").split("\n")]


def compare_file(learner: Path, name: str, show_diff: bool) -> bool:
    mine, ref = learner / name, REFERENCE / name
    if not mine.is_file():
        print(f"  {BAD} {name}: missing")
        return False
    yours, expected = normalized(mine), normalized(ref)
    if yours == expected:
        print(f"  {OK} {name}")
        return True
    mine_text = [(n, line) for n, line in enumerate(yours, start=1) if line.strip()]
    ref_text = [(n, line) for n, line in enumerate(expected, start=1) if line.strip()]
    if [line for _, line in mine_text] == [line for _, line in ref_text]:
        print(f"  {OK} {name} (blank lines only)")
        return True
    for (ln, a), (rln, b) in zip(mine_text, ref_text):
        if a != b:
            print(f"  {BAD} {name}: line {ln} vs reference {rln}: {a!r} != {b!r}")
            break
    if show_diff:
        for line in difflib.unified_diff(expected, yours, "ref/" + name, "yours/" + name, lineterm="", n=1):
            print("    " + line)
    return False


def run_cmd(learner: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, *args], cwd=learner, capture_output=True, text=True, timeout=300)


def check_stage(learner: Path, stage: int, show_diff: bool) -> bool:
    print(f"\nStage {stage}")
    ok = True
    for name in STAGES[stage]:
        ok = compare_file(learner, name, show_diff) and ok
    if not ok:
        return False
    if stage == 1:
        res = run_cmd(learner, "-m", "docai.failures", "DOC-03")
        good = res.returncode == 0 and "F1_scanned_image_only" in res.stdout
        print(f"  {OK if good else BAD} runtime check: docai.failures DOC-03")
        return good
    if stage == 2:
        r1 = run_cmd(learner, "-m", "docai.tables", "DOC-01")
        r2 = run_cmd(learner, "-m", "docai.tables", "DOC-09")
        good = r1.returncode == 0 and json.loads(r1.stdout)["reconciliation"]["reconciled"] is True \
            and r2.returncode == 0 and json.loads(r2.stdout)["reconciliation"]["diff"] == 500.0
        print(f"  {OK if good else BAD} runtime check: bank reconciliation DOC-01 pass / DOC-09 fail")
        return good
    if stage == 3:
        r = run_cmd(learner, "-m", "docai.schemas")
        good = r.returncode == 0 and "bank_statement" in r.stdout and "document_result" in r.stdout
        print(f"  {OK if good else BAD} runtime check: JSON Schema export")
        return good
    if stage == 6:
        r = run_cmd(learner, "-m", "unittest", "discover", "-s", "tests")
        good = r.returncode == 0
        print(f"  {OK if good else BAD} runtime check: unit tests ({r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'no output'})")
        return good
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", help="1..6 or all")
    parser.add_argument("--dir", type=Path, default=Path.cwd())
    parser.add_argument("--diff", action="store_true")
    args = parser.parse_args()
    learner = args.dir.resolve()
    stages = list(STAGES) if args.stage == "all" else list(range(1, int(args.stage) + 1))
    all_ok = all([check_stage(learner, s, args.diff) for s in stages])
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()

"""Copy one stage's exact reference listings into a learner directory."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil

REFERENCE = Path(__file__).resolve().parent / "project"
STAGES = {
    1: (
        ".gitignore",
        ".env.example",
        "requirements.txt",
        "docai/__init__.py",
        "docai/multilingual.py",
        "docai/dataset.py",
        "docai/failures.py",
        "data/manifest.json",
    ),
    2: ("docai/engines.py", "docai/tables.py"),
    3: ("docai/schemas.py", "docai/evidence.py", "AGENTS.md", "skills/review-extraction-trace/SKILL.md"),
    4: ("docai/validate.py", "docai/review.py"),
    5: ("data/matching_rules.md", "data/language_samples.json", "docai/metrics.py"),
    6: ("data/question_bank.json", "docai/pipeline.py", "docai/benchmark.py", "tests/test_docai.py"),
}
STAGE_DIRS = {
    1: ("data/pdfs",),
    6: ("data/gold", "data/saved_model_outputs"),
}


def _copy_file(src: Path, dst: Path) -> None:
    if dst.exists() and dst.read_bytes() != src.read_bytes():
        raise ValueError(f"file differs: {dst.name}. Save your draft separately before copying.")
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)


def build(stage: int, destination: Path) -> None:
    if destination == REFERENCE or REFERENCE in destination.parents:
        raise ValueError("choose a directory outside the reference project")
    for earlier in range(1, stage):
        for name in STAGES[earlier]:
            if not (destination / name).is_file():
                raise ValueError(f"stage {earlier} is incomplete: {name}")
    # Check before copying so we fail atomically on edits
    for name in STAGES[stage]:
        target = destination / name
        if target.exists() and target.read_bytes() != (REFERENCE / name).read_bytes():
            raise ValueError(f"file differs: {name}. Save your draft separately before copying.")
    for name in STAGES[stage]:
        _copy_file(REFERENCE / name, destination / name)
    for rel_dir in STAGE_DIRS.get(stage, ()):
        src_dir = REFERENCE / rel_dir
        dst_dir = destination / rel_dir
        for item in sorted(src_dir.iterdir()):
            if item.is_file():
                _copy_file(item, dst_dir / item.name)
    print(f"Stage {stage} files ready in {destination}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy one Document AI course stage into a learner directory.")
    parser.add_argument("stage", choices=sorted(STAGES), type=int)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        build(args.stage, args.directory.resolve())
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

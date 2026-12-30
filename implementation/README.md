# Implementation: build the Document AI pipeline step by step

Build the full project from an empty folder (`implementation/learner-docai`) across **5 modules plus the capstone**. Every command works on a **CPU** with saved model outputs — no GPU or paid API key needed.

```text
AIM_Document_AI_Messy_PDFs_to_Trusted_JSON/
├── project/                          finished reference answer key (never edit it)
├── build_stage.py                    copies one stage's exact files into learner-docai/
└── implementation/                   ← you are here
    ├── README.md                     this page
    ├── check.py                      stage progress checker (python ../check.py <stage>)
    ├── compare.py                    full comparator vs project/ (files + 14 tests + benchmark)
    └── guide/
        ├── 00-setup.md
        ├── 01-module-1-failure-modes.md
        ├── 02-module-2-engines-tables.md
        ├── 03-module-3-schema-evidence.md
        ├── 04-module-4-validation-review.md
        ├── 05-module-5-multilingual-metrics.md
        ├── 06-capstone-mixedbatch-50.md
        ├── 07-run-the-finished-project.md
        ├── 08-walkthrough-cpu-run.md
        ├── COMMANDS-macOS-vs-Windows.md
        └── TROUBLESHOOTING.md
```

## Route

| Stage | Guide | Runtime | Deliverable |
|---:|---|---:|---|
| 0 | [Setup](guide/00-setup.md) | 20 min | Python env + `learner-docai/` workspace |
| 1 | [Failure modes](guide/01-module-1-failure-modes.md) | 28 min | `MixedBatch-50` + naive `F1`–`F7` diagnostics |
| 2 | [Engines & tables](guide/02-module-2-engines-tables.md) | 60 min | Page router, spend cap, bank statement reconciliation |
| 3 | [Schema & evidence](guide/03-module-3-schema-evidence.md) | 58 min | Pydantic v2 + JSON Schema + page-evidence verification |
| 4 | [Validation & review](guide/04-module-4-validation-review.md) | 56 min | Format/arithmetic/cross-doc validation + review queue |
| 5 | [Multilingual & metrics](guide/05-module-5-multilingual-metrics.md) | 56 min | Hindi/Bengali CER/WER + precision/recall/escape/cost |
| 6 | [Capstone](guide/06-capstone-mixedbatch-50.md) | 42 min | Full pipeline, 6 ablations, 7/7 rubric |
| 7 | [Run finished project](guide/07-run-the-finished-project.md) | 15 min | Quick command reference |
| 8 | [CPU walkthrough](guide/08-walkthrough-cpu-run.md) | 10 min | Verified sample outputs |

Run from inside `implementation/learner-docai`:

```bash
python ../check.py 1
python ../check.py all
python ../compare.py
```

Begin with [Step 0: Setup](guide/00-setup.md).

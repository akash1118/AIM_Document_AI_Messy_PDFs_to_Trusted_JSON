# Video Recording Script: Document AI — Messy PDFs to Trusted JSON

> **Status:** Videos will be uploaded later. This script defines the talk track, live-coding order, terminal commands, expected outputs, and quiz cues for all **10 standalone episodes (300 minutes total)** across **5 modules + capstone**.

## Inside every video (8-beat structure)

Every episode follows the exact same format from the course outline:
1. **Cold open with real stakes** (2 min)
2. **One-sentence objective** (1 min)
3. **Analogy and worked BFSI example** (5 min)
4. **Hands-on demo with an error-and-recovery step** (10–18 min)
5. **Your-turn exercise** (3–4 min)
6. **Mistakes seen in production** (3 min)
7. **3 things to remember** (2 min)
8. **Self-check quiz** — feeds `project/data/question_bank.json` (70% pass target) (2 min)

### Script cue legend

| Cue | Meaning |
|---|---|
| **SAY** | Talk track (adapt naturally; keep captions generated from scripts) |
| **TYPE** | Files to create in `implementation/learner-docai/` |
| **RUN** | Terminal command run inside `learner-docai/` |
| **EXPECT** | Real verified output to pause on and highlight |
| **ERROR→RECOVER** | Intentional error shown live and fixed on camera |
| **ASK** | Audience question before revealing the answer |

## Recommended IDE & Recording Setup

Use **VS Code** with the Microsoft Python/Pylance extensions, Screencast mode enabled, font size 18 (editor) / 16 (terminal), minimap off, and AI inline suggestions disabled so learners follow typed code step by step. Run everything on a **CPU** — no GPU or paid API key needed.

## Episode Overview (300 min total)

1. **Why your PDF pipeline lies: 7 failure modes** · Failure modes · **28 min**
2. **Parsers, OCR or vision models, page by page** · Engines · **30 min**
3. **Tables: bank statements that reconcile** · Engines · **30 min**
4. **Schema first with Pydantic and JSON Schema** · Schema and sources · **30 min**
5. **Every field needs a receipt: page evidence** · Schema and sources · **28 min**
6. **Validation that catches real errors** · Validation and review · **28 min**
7. **Confidence and review queues** · Validation and review · **28 min**
8. **Hindi, Bengali and bad scans** · Multilingual and metrics · **28 min**
9. **Measure it: precision, recall, cost per page** · Multilingual and metrics · **28 min**
10. **Capstone: 50 messy documents to trusted JSON** · Capstone · **42 min**

For the full minute-by-minute 300-minute script, see [RECORDING-SCRIPT-5H.md](RECORDING-SCRIPT-5H.md). For a quick project-demo recording, see [RECORDING-SCRIPT-RUN-PROJECT.md](RECORDING-SCRIPT-RUN-PROJECT.md).

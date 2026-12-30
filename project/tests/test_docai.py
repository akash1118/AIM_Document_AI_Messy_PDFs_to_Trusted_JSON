"""Offline CPU-first unit and capstone acceptance tests for Document AI."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from docai.benchmark import evaluate_all
from docai.dataset import (
    LANG_SAMPLES_PATH,
    ROOT,
    load_gold,
    load_manifest,
    load_saved_output,
)
from docai.engines import SpendCapExceeded, SpendTracker, extract_document_pages, profile_page, route_page
from docai.evidence import verify_document_evidence
from docai.failures import inspect_pdf_naive
from docai.metrics import compute_metrics, fields_match
from docai.multilingual import (
    char_error_rate,
    detect_script,
    language_error_report,
    normalize_digits,
    word_error_rate,
)
from docai.pipeline import process_document, run_batch
from docai.review import assign_review_status
from docai.schemas import DocumentResult, EvidencedField, PageEvidence, export_json_schemas, validate_against_schema
from docai.tables import parse_amount, reconcile_bank_statement
from docai.validate import validate_arithmetic, validate_cross_document, validate_format


class DatasetAndFailureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = load_manifest()
        cls.by_id = {d["doc_id"]: d for d in cls.manifest["documents"]}

    def test_mixedbatch50_composition(self) -> None:
        self.assertEqual(self.manifest["document_count"], 50)
        self.assertEqual(self.manifest["bilingual_count"], 10)
        types = {}
        for d in self.manifest["documents"]:
            types[d["doc_type"]] = types.get(d["doc_type"], 0) + 1
            self.assertTrue((ROOT / d["pdf_relpath"]).is_file())
        self.assertEqual(types, {
            "bank_statement": 10,
            "gst_invoice": 10,
            "salary_slip": 10,
            "insurance_claim": 10,
            "account_opening": 10,
        })

    def test_naive_failure_mode_detection(self) -> None:
        scan_pages = inspect_pdf_naive(ROOT / self.by_id["DOC-03"]["pdf_relpath"])
        self.assertEqual(scan_pages[0]["naive_chars"], 0)
        self.assertIn("F1_scanned_image_only", scan_pages[0]["detected_modes"])

        garbled_pages = inspect_pdf_naive(ROOT / self.by_id["DOC-04"]["pdf_relpath"])
        self.assertIn("F2_broken_unicode_cmap", garbled_pages[0]["detected_modes"])

        two_col_pages = inspect_pdf_naive(ROOT / self.by_id["DOC-05"]["pdf_relpath"])
        self.assertIn("F3_multi_column_reading_order", two_col_pages[0]["detected_modes"])

        hi_pages = inspect_pdf_naive(ROOT / self.by_id["DOC-07"]["pdf_relpath"])
        self.assertEqual(hi_pages[0]["script"], "hi+en")
        self.assertIn("F6_bilingual_indic_font", hi_pages[0]["detected_modes"])

        bn_pages = inspect_pdf_naive(ROOT / self.by_id["DOC-08"]["pdf_relpath"])
        self.assertEqual(bn_pages[0]["script"], "bn+en")
        self.assertIn("F6_bilingual_indic_font", bn_pages[0]["detected_modes"])


class RoutingAndTableTests(unittest.TestCase):
    def test_spend_cap_blocks_over_budget_call(self) -> None:
        tracker = SpendTracker(cap_usd=0.02)
        tracker.reserve(0.012)
        with self.assertRaises(SpendCapExceeded):
            tracker.reserve(0.012)

    def test_page_router_prefers_cheapest_reliable_engine(self) -> None:
        eng_clean, _ = route_page({"chars": 500, "images": 0, "garble_score": 0.0, "script": "en", "two_col": False, "table_hint": False, "stamp_hint": False})
        self.assertEqual(eng_clean, "pymupdf_text")

        eng_tbl, _ = route_page({"chars": 500, "images": 0, "garble_score": 0.0, "script": "en", "two_col": False, "table_hint": True, "stamp_hint": False})
        self.assertEqual(eng_tbl, "pdfplumber_layout")

        eng_scan_cpu, _ = route_page({"chars": 0, "images": 1, "garble_score": 0.0, "script": "en", "two_col": False, "table_hint": False, "stamp_hint": False}, allow_vlm=False)
        self.assertEqual(eng_scan_cpu, "tesseract_ocr")

    def test_bank_statement_reconciliation_catches_mismatch(self) -> None:
        txns = [
            {"date": "2026-11-02", "description": "CREDIT", "debit": 0.0, "credit": 5000.0, "balance": 15000.0},
            {"date": "2026-11-04", "description": "DEBIT", "debit": 1200.0, "credit": 0.0, "balance": 13800.0},
        ]
        ok = reconcile_bank_statement(txns, 10000.0, 5000.0, 1200.0, 13800.0)
        self.assertTrue(ok["reconciled"])
        bad = reconcile_bank_statement(txns, 10000.0, 5000.0, 1200.0, 14300.0)
        self.assertFalse(bad["reconciled"])
        self.assertTrue(any("summary_mismatch" in i for i in bad["issues"]))

    def test_parse_amount_variants(self) -> None:
        self.assertEqual(parse_amount("₹1,23,456.78"), 123456.78)
        self.assertEqual(parse_amount("(500.25)"), -500.25)
        self.assertEqual(parse_amount("120.50 Dr"), -120.50)
        self.assertEqual(parse_amount("১২৩.৪৫"), 123.45)


class SchemaEvidenceValidationTests(unittest.TestCase):
    def test_json_schema_exports_all_doc_types(self) -> None:
        schemas = export_json_schemas()
        self.assertEqual(set(schemas.keys()), {
            "document_result", "bank_statement", "gst_invoice",
            "salary_slip", "insurance_claim", "account_opening",
        })

    def test_evidence_verification_rejects_hallucinated_citation(self) -> None:
        fields = {
            "grand_total": EvidencedField(
                value=6372.0,
                evidence=PageEvidence(page=2, quote="Grand Total: 999999.00", engine="vlm_or_hosted"),
                ocr_confidence=0.95,
            )
        }
        cov = verify_document_evidence(fields, {1: "Grand Total: 6372.00"})
        self.assertEqual(cov, 0.0)
        self.assertFalse(fields["grand_total"].evidence.verified)

    def test_format_and_arithmetic_validators(self) -> None:
        inv_fields = {
            "gstin": EvidencedField(value="BADGSTIN", ocr_confidence=0.9),
            "subtotal": EvidencedField(value=1000.0, ocr_confidence=0.9),
            "cgst": EvidencedField(value=90.0, ocr_confidence=0.9),
            "sgst": EvidencedField(value=90.0, ocr_confidence=0.9),
            "grand_total": EvidencedField(value=1280.0, ocr_confidence=0.9),
        }
        fmt_issues = validate_format("gst_invoice", inv_fields)
        arith_issues = validate_arithmetic("gst_invoice", inv_fields)
        self.assertTrue(any("invalid_gstin" in i for i in fmt_issues))
        self.assertTrue(any("invoice_total_mismatch" in i for i in arith_issues))

    def test_cross_doc_validator_detects_duplicate_invoice(self) -> None:
        r1 = DocumentResult(
            doc_id="DOC-11", doc_type="gst_invoice", document_language="en", outcome="accepted",
            page_count=1, engine_cost_usd=0.001,
            fields={"invoice_number": EvidencedField(value="INV-DUP-1", ocr_confidence=0.95)},
        )
        r2 = DocumentResult(
            doc_id="DOC-12", doc_type="gst_invoice", document_language="en", outcome="accepted",
            page_count=1, engine_cost_usd=0.001,
            fields={"invoice_number": EvidencedField(value="INV-DUP-1", ocr_confidence=0.95)},
        )
        issues = validate_cross_document([r1, r2])
        self.assertTrue(any("duplicate_invoice_number" in i for i in issues))


class MultilingualAndMetricsTests(unittest.TestCase):
    def test_indic_digits_and_script_detection(self) -> None:
        self.assertEqual(normalize_digits("०१२३४५६७८९"), "0123456789")
        self.assertEqual(normalize_digits("০১২৩৪৫৬৭৮৯"), "0123456789")
        self.assertEqual(detect_script("वेतन पर्ची Salary Slip"), "hi+en")
        self.assertEqual(detect_script("বেতন স্লিপ Salary Slip"), "bn+en")
        self.assertEqual(detect_script("Clean English text only"), "en")

    def test_per_language_cer_wer(self) -> None:
        samples = json.loads(LANG_SAMPLES_PATH.read_text(encoding="utf-8"))
        rep = language_error_report(samples)
        self.assertIn("en", rep)
        self.assertIn("hi", rep)
        self.assertIn("bn", rep)
        # Bengali sample errors intentionally higher than English
        self.assertGreater(rep["bn"]["cer"], rep["en"]["cer"])

    def test_matching_rules_numeric_and_fuzzy(self) -> None:
        self.assertTrue(fields_match("grand_total", 100.005, 100.00))
        self.assertFalse(fields_match("grand_total", 100.50, 100.00))
        self.assertTrue(fields_match("account_holder", "Mr. Aarav Sharma", "Sharma Aarav"))
        self.assertFalse(fields_match("pan", "ABCDE1234F", "ABCDE1234G"))

    def test_full_capstone_rubric_passes_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = evaluate_all(Path(tmp) / "bench", ["naive_baseline", "full_offline_cpu", "full_with_saved_vlm"], reviewer_rate_usd=18.0)
            self.assertEqual(len(report["capstone_rubric"]), 7)
            for item in report["capstone_rubric"]:
                self.assertTrue(item["passed"], msg=f"Rubric failed: {item}")
            full = report["variants"]["full_with_saved_vlm"]
            base = report["variants"]["naive_baseline"]
            self.assertGreater(full["overall"]["f1"], base["overall"]["f1"])
            self.assertGreaterEqual(full["citation_coverage"], 0.95)
            self.assertGreater(full["cost"]["cost_per_page_incl_review_usd"], full["cost"]["engine_cost_per_page_usd"])


if __name__ == "__main__":
    unittest.main()

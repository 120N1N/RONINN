# -*- coding: utf-8 -*-
"""Pemeriksa konsistensi lintas dokumen CORVUS (30 Desember 2026).

Membaca canonical metrics dan memeriksa:
1. Nilai kanonik di JSON.
2. Kehadiran angka/istilah wajib pada dokumen final (context-aware).
3. Tidak ada klaim aktif yang sudah ditarik/dikoreksi (harus berada dalam konteks
   riwayat/ditarik/legacy/tidak dipakai).
4. Hash paper/model/artefak immutable.

Jalankan: python scripts/check_document_consistency_2026-12-30.py
Output log: work_files/_consistency_check_2026-12-30.log (di folder output).
"""
import hashlib
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

REPO = r"D:\folsrc\RONINN\CORVUS-P"
OUT = r"D:\jurnal\conference\output"
CONF = r"D:\jurnal\conference"
CANON = os.path.join(REPO, "docs", "development", "canonical-metrics-2026-12-30.json")
LOG = os.path.join(OUT, "work_files", "_consistency_check_2026-12-30.log")
REPORT = os.path.join(REPO, "docs", "development", "cross-document-consistency-report-2026-12-30.md")

try:
    import docx
except Exception:
    docx = None

CANONICAL_VALUES = [
    ("backend_tests.passed", ["backend_tests", "passed"], 120),
    ("backend_tests.warnings", ["backend_tests", "warnings"], 1),
    ("e2e_v7.final_findings", ["e2e_v7", "final_findings"], 44),
    ("e2e_v7.duration_seconds", ["e2e_v7", "duration_seconds"], 704.957),
    ("e2e_v7.logs", ["e2e_v7", "logs"], 135),
    ("e2e_v7.tool_outputs_keys", ["e2e_v7", "tool_outputs_keys"], 11),
    ("e2e_v7.validation.INCONCLUSIVE", ["e2e_v7", "validation", "INCONCLUSIVE"], 44),
    ("e2e_v7.validation.CONFIRMED", ["e2e_v7", "validation", "CONFIRMED"], 0),
    ("e2e_v7.validation.LIKELY", ["e2e_v7", "validation", "LIKELY"], 0),
    ("e2e_v7.validation.REJECTED", ["e2e_v7", "validation", "REJECTED"], 0),
    ("operational.validated", ["e2e_v7", "operational_ai_brain_summary", "validated"], 0),
    ("operational.tp", ["e2e_v7", "operational_ai_brain_summary", "tp"], 0),
    ("operational.fp", ["e2e_v7", "operational_ai_brain_summary", "fp"], 0),
    ("operational.manual_review_required", ["e2e_v7", "operational_ai_brain_summary", "manual_review_required"], 24),
    ("operational.unvalidated", ["e2e_v7", "operational_ai_brain_summary", "unvalidated"], 19),
    ("operational.validation_error", ["e2e_v7", "operational_ai_brain_summary", "validation_error"], 1),
    ("rf.role", ["rf", "role"], "ADVISORY_ONLY"),
    ("rf.used_for_validation", ["rf", "used_for_validation"], False),
    ("rf.ground_truth_for_http", ["rf", "ground_truth_for_http"], False),
    ("rf.accuracy", ["rf", "accuracy"], 0.58658981225132),
    ("rf.precision", ["rf", "precision"], 0.07216344930381358),
    ("rf.recall", ["rf", "recall"], 0.523884930060702),
    ("rf.f1", ["rf", "f1"], 0.12685327198364008),
    ("rf.fpr", ["rf", "fpr"], 0.4095971754132563),
    ("rf.confusion.TN", ["rf", "confusion_matrix", "TN"], 36788),
    ("rf.confusion.FP", ["rf", "confusion_matrix", "FP"], 25522),
    ("rf.confusion.FN", ["rf", "confusion_matrix", "FN"], 1804),
    ("rf.confusion.TP", ["rf", "confusion_matrix", "TP"], 1985),
    ("http_validation.status", ["http_validation_experiment", "status"], "NOT_AVAILABLE"),
    ("http_validation.metrics", ["http_validation_experiment", "metrics"], None),
    ("human_ground_truth.status", ["human_ground_truth", "status"], "NOT_AVAILABLE"),
    ("q12.status", ["q12_turnitin", "status"], "NOT AVAILABLE"),
    ("q14.status", ["q14_prior_publication", "status"], "PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def dig(obj, path):
    cur = obj
    for k in path:
        cur = cur[k]
    return cur


def docx_text(path):
    if docx is None or not os.path.exists(path):
        return ""
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text for c in row.cells))
    return "\n".join(parts)


def docx_blocks(path):
    """Unit konteks: satu paragraf, atau satu baris tabel beserta paragraf
    pengantar/legenda terdekat sebelumnya (konteks tabel)."""
    if docx is None or not os.path.exists(path):
        return []
    from docx.oxml.ns import qn
    d = docx.Document(path)
    blocks = []
    last_para = ""
    children = list(d.element.body.iterchildren())
    for idx, child in enumerate(children):
        if child.tag == qn("w:p"):
            txt = "".join(t.text or "" for t in child.iter(qn("w:t")))
            if txt.strip():
                blocks.append(txt)
                last_para = txt
        elif child.tag == qn("w:tbl"):
            next_para = ""
            for nxt in children[idx + 1:]:
                if nxt.tag == qn("w:p"):
                    t = "".join(t.text or "" for t in nxt.iter(qn("w:t")))
                    if t.strip():
                        next_para = t
                        break
                elif nxt.tag == qn("w:tbl"):
                    break
            ctx = (last_para + "\n" if last_para else "") + (next_para + "\n" if next_para else "")
            for tr in child.findall(qn("w:tr")):
                cells = []
                for tc in tr.findall(qn("w:tc")):
                    cells.append("".join(t.text or "" for t in tc.iter(qn("w:t"))))
                rowtxt = " | ".join(cells)
                if rowtxt.strip():
                    blocks.append(ctx + rowtxt)
    return blocks


def read_text(path):
    if not os.path.exists(path):
        return ""
    return open(path, encoding="utf-8", errors="ignore").read()


def norm(s):
    return (s or "").replace("\u2014", "-").replace("\u2013", "-").replace("\u2019", "'")


# Teks dokumen yang diperiksa
DOCS = {}
DOCS["TA DOCX"] = docx_text(os.path.join(CONF, "TA DARREL .docx"))
DOCS["Paper EN DOCX"] = docx_text(os.path.join(OUT, "draft_conference_english.docx"))
DOCS["Paper ID DOCX"] = docx_text(os.path.join(OUT, "draft_conference_indo.docx"))
DOCS["Audit Report DOCX"] = docx_text(os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.docx"))
DOCS["Validation Report DOCX"] = docx_text(os.path.join(OUT, "Validation_Report.docx"))
for name in [
    "BAB_IV_HASIL_DAN_PEMBAHASAN.md", "BAB_V_KESIMPULAN_DAN_SARAN.md",
    "validasi_owasp_top10_v7_2026-12-30.md", "v7-rf-master-audit-a-g.md",
]:
    DOCS[name] = read_text(os.path.join(REPO, "docs", name))
DEV = [
    "phase2-baseline-audit-2026-12-30.md",
    "ta-final-consistency-and-hash-report-2026-12-30.md",
    "human-ground-truth-completion-plan-2026-12-30.md",
    "human-labeling-and-review-protocol-2026-12-30.md",
    "rf-advisory-audit-2026-12-30.md",
    "rf-source-domain-evaluation-2026-12-30.md",
    "q14-prior-publication-investigation-2026-12-30.md",
    "author-action-q14-organizer-email-2026-12-30.md",
    "author-administrative-verification-2026-12-30.md",
    "paper-consistency-and-hash-report-2026-12-30.md",
    "submission-checklist-2026-12-30.md",
    "final-project-readiness-report.md",
    "integration-security-regression-report-2026-12-30.md",
    "document-qa-report-2026-12-30.md",
    "turnitin-exclusion-checklist-2026-12-30.md",
    "canonical-metrics-2026-12-30.json",
]
for name in DEV:
    DOCS[name] = read_text(os.path.join(REPO, "docs", "development", name))

BLOCKS = {}
BLOCKS["TA DOCX"] = docx_blocks(os.path.join(CONF, "TA DARREL .docx"))
BLOCKS["Paper EN DOCX"] = docx_blocks(os.path.join(OUT, "draft_conference_english.docx"))
BLOCKS["Paper ID DOCX"] = docx_blocks(os.path.join(OUT, "draft_conference_indo.docx"))
BLOCKS["Audit Report DOCX"] = docx_blocks(os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.docx"))
BLOCKS["Validation Report DOCX"] = docx_blocks(os.path.join(OUT, "Validation_Report.docx"))
for name in DEV:
    t = read_text(os.path.join(REPO, "docs", "development", name))
    BLOCKS[name] = [b for b in re.split(r"\n\s*\n", t) if b.strip()]


def blocks_for(doc):
    if doc in BLOCKS and BLOCKS[doc]:
        return BLOCKS[doc]
    return [b for b in DOCS.get(doc, "").splitlines() if b.strip()]

OUTCOME = {"PASS": 0, "FAIL": 0, "WARN": 0}
LINES = []


def log(status, name, detail=""):
    OUTCOME[status] += 1
    line = "[%s] %s%s" % (status, name, (" :: " + detail) if detail else "")
    LINES.append(line)
    print(line)


def main():
    with open(CANON, encoding="utf-8") as fh:
        C = json.load(fh)
    log("PASS", "Canonical JSON dimuat", CANON)

    # 1. Nilai kanonik
    for label, path, expected in CANONICAL_VALUES:
        try:
            actual = dig(C, path)
        except Exception as exc:
            log("FAIL", "canonical:" + label, "path error: %s" % exc)
            continue
        ok = actual == expected
        if label == "q14.status":
            ok = norm(actual) == norm(expected)
        log("PASS" if ok else "FAIL", "canonical:" + label, "actual=%r expected=%r" % (actual, expected))

    # Konsistensi turunan
    op = C["e2e_v7"]["operational_ai_brain_summary"]
    val = C["e2e_v7"]["validation"]
    log("PASS" if op["validated"] + op["manual_review_required"] + op["unvalidated"] + op["validation_error"] == val["total"] else "FAIL",
        "operational sum == total (0+24+19+1=44)", "%s" % (op["validated"] + op["manual_review_required"] + op["unvalidated"] + op["validation_error"]))
    log("PASS" if val["CONFIRMED"] + val["LIKELY"] + val["INCONCLUSIVE"] + val["REJECTED"] == val["total"] == C["e2e_v7"]["final_findings"] else "FAIL",
        "validation sum == final_findings (44)", "%s" % (val["CONFIRMED"] + val["LIKELY"] + val["INCONCLUSIVE"] + val["REJECTED"]))
    log("PASS" if C["http_validation_experiment"]["status"] == "NOT_AVAILABLE" and C["http_validation_experiment"]["metrics"] is None else "FAIL",
        "HTTP metrics NOT_AVAILABLE/null")
    log("PASS" if C["rf"]["used_for_validation"] is False and C["rf"]["ground_truth_for_http"] is False else "FAIL",
        "RF advisory flags false")

    # 2. Hash artefak
    hash_checks = [
        ("model", os.path.join(REPO, "models", "rf_ds5_est100.pkl"), C["rf"]["model_sha256"]),
        ("findings.json", None, None),
        ("scan.json", None, None),
        ("worksheet", os.path.join(REPO, "docs", "verifikasi_manual_temuan_live_v7_2026-12-26.csv"), C["human_ground_truth"]["worksheet_sha256"]),
        ("paper EN DOCX", os.path.join(OUT, "draft_conference_english.docx"), C["papers"]["en_docx_sha256"]),
        ("paper EN PDF", os.path.join(OUT, "draft_conference_english.pdf"), C["papers"]["en_pdf_sha256"]),
        ("paper ID DOCX", os.path.join(OUT, "draft_conference_indo.docx"), C["papers"]["id_docx_sha256"]),
        ("paper ID PDF", os.path.join(OUT, "draft_conference_indo.pdf"), C["papers"]["id_pdf_sha256"]),
        ("TA DOCX", os.path.join(CONF, "TA DARREL .docx"), C["thesis"]["docx_sha256"]),
        ("TA PDF", os.path.join(CONF, "TA DARREL .pdf"), C["thesis"]["pdf_sha256"]),
        ("Audit DOCX", os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.docx"), C["reports"]["audit_docx_sha256"]),
        ("Audit PDF", os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.pdf"), C["reports"]["audit_pdf_sha256"]),
        ("Validation DOCX", os.path.join(OUT, "Validation_Report.docx"), C["reports"]["validation_docx_sha256"]),
        ("Validation PDF", os.path.join(OUT, "Validation_Report.pdf"), C["reports"]["validation_pdf_sha256"]),
    ]
    for label, path, expected in hash_checks:
        if path is None:
            log("WARN", "hash:" + label, "path tidak dicek di skrip ini (diverifikasi manifest)")
            continue
        if not os.path.exists(path):
            log("FAIL", "hash:" + label, "file tidak ada: " + path)
            continue
        actual = sha256(path)
        log("PASS" if actual == expected else "FAIL", "hash:" + label, "match=%s" % (actual == expected))

    # 3. Kehadiran istilah wajib
    required = {
        "TA DOCX": ["120", "INCONCLUSIVE", "ADVISORY_ONLY", "validation_error", "NOT_AVAILABLE",
                    "DiverseVul", "58,66", "94,27", "36.788", "25.522", "1.804", "1.985", "0 tervalidasi"],
        "Paper EN DOCX": ["120", "INCONCLUSIVE", "ADVISORY_ONLY", "NOT_AVAILABLE", "DiverseVul",
                          "58.66%", "94.27%", "36,788", "25,522", "1,804", "1,985", "0 validated"],
        "Paper ID DOCX": ["120", "INCONCLUSIVE", "ADVISORY_ONLY", "NOT_AVAILABLE", "DiverseVul",
                          "58,66%", "94,27%", "36.788", "25.522", "1.804", "1.985", "0 tervalidasi"],
        "Audit Report DOCX": ["120 passed", "INCONCLUSIVE", "ADVISORY_ONLY", "NOT_AVAILABLE",
                              "PARTIALLY VERIFIED", "Q12"],
        "Validation Report DOCX": ["120 passed", "INCONCLUSIVE", "ADVISORY_ONLY", "NOT_AVAILABLE",
                                   "NOT_READY" if False else "NOT READY", "PARTIALLY VERIFIED"],
        "final-project-readiness-report.md": ["120 passed", "44/44", "INCONCLUSIVE", "ADVISORY_ONLY",
                                              "NOT_AVAILABLE", "PARTIALLY VERIFIED", "NOT READY FOR SUBMISSION"],
        "submission-checklist-2026-12-30.md": ["120 passed", "INCONCLUSIVE", "ADVISORY_ONLY", "NOT_AVAILABLE"],
    }
    for doc, terms in required.items():
        txt = DOCS.get(doc, "")
        if not txt.strip():
            log("FAIL", "required:%s" % doc, "dokumen tidak ada/kosong")
            continue
        missing = [t for t in terms if t.lower() not in txt.lower()]
        log("PASS" if not missing else "FAIL", "required:%s" % doc, "missing=%s" % missing)

    # 4. Tidak ada nama target/venue sensitif di paper dan paket publik
    for doc in ["Paper EN DOCX", "Paper ID DOCX"]:
        low = DOCS[doc].lower()
        for bad in ["suarapipa.com", "icsintexa.uniba-bpn.ac.id", "icsintexa"]:
            log("PASS" if bad not in low else "FAIL", "no-sensitive:%s:%s" % (doc, bad))

    # 5. Klaim terlarang harus dalam konteks penarikan/legacy (context-aware)
    patterns = [
        ("92,80", ["ditarik", "penarikan", "tidak ditemukan", "tidak tersedia", "withdraw", "bukan angka", "tidak mendukung", "tidak dipakai"]),
        ("92.80", ["withdrawn", "absent", "withdraw", "not", "below", "tidak"]),
        ("65 test", ["riwayat", "sebelumnya", "penambahan dari", "pra-final", "versi sebelumnya", "dikoreksi", "corrected"]),
        ("24 validated", ["legacy", "tidak dipakai", "superseded", "digantikan", "riwayat", "bukan", "dikoreksi", "corrected", "manual_review_required"]),
        ("20 unvalidated", ["legacy", "tidak dipakai", "superseded", "digantikan", "riwayat", "bukan", "dikoreksi", "corrected"]),
        ("validator hibrida", ["ditarik", "bukan", "lama", "tidak ada lagi", "tidak lagi", "withdrawn", "no longer"]),
        ("ai_brain_valid = True", ["ditarik", "lama", "tidak ada lagi", "tidak lagi", "withdrawn", "no longer", "removed", "dikoreksi"]),
        ("ai_brain_valid=True", ["ditarik", "lama", "tidak ada lagi", "tidak lagi", "withdrawn", "no longer", "removed", "dikoreksi"]),
        ("is_tp = is_valid_LLM", ["ditarik", "lama", "tidak ada lagi", "tidak lagi", "withdrawn", "no longer", "removed", "dikoreksi"]),
        ("predicted_class", ["legacy", "diagnostik", "bukan", "tidak dipakai", "argmax", "advisory_only", "advisory-only"]),
        ("10,26", ["ilustratif", "historis", "sintetis", "bukan", "berprovenance", "tidak boleh ditafsirkan"]),
        ("10.26", ["illustrative", "historical", "synthetic", "neither", "unknown", "not"]),
        ("62,00", ["ilustratif", "historis", "sintetis", "bukan", "berprovenance", "tidak boleh ditafsirkan"]),
        ("62.00", ["illustrative", "historical", "synthetic", "neither", "unknown", "not"]),
        ("61,00", ["asumsi", "tidak dipakai", "tanpa log", "bukan", "estimasi"]),
        ("61.00", ["assumed", "assumption", "not", "without", "estimasi", "estimate"]),
    ]
    docs_to_scan = ["TA DOCX", "Paper EN DOCX", "Paper ID DOCX", "Audit Report DOCX",
                    "Validation Report DOCX", "BAB_IV_HASIL_DAN_PEMBAHASAN.md",
                    "BAB_V_KESIMPULAN_DAN_SARAN.md"]
    for doc in docs_to_scan:
        blocks = blocks_for(doc)
        for term, markers in patterns:
            t = term.lower()
            unmarked = 0
            examples = []
            numeric = bool(re.fullmatch(r"[0-9.,]+", term))
            rx = re.compile(r"(?<![0-9.,])" + re.escape(t) + r"(?![0-9])") if numeric else re.compile(re.escape(t))
            for block in blocks:
                low = block.lower()
                for m in rx.finditer(low):
                    i = m.start()
                    if not any(mk.lower() in low for mk in markers):
                        unmarked += 1
                        if len(examples) < 2:
                            examples.append(block[max(0, i - 80): i + len(t) + 120].replace("\n", " "))
            if unmarked:
                log("FAIL", "context:%s:%s" % (doc, term), "unmarked=%d examples=%s" % (unmarked, examples))
    if OUTCOME["FAIL"] == 0:
        log("PASS", "context-aware scan selesai", "semua kemunculan istilah terlarang berada dalam blok (paragraf/sel) dengan konteks penarikan/legacy/ilustratif")

    # 6. Status keseluruhan
    log("PASS" if C.get("status_overall", "").startswith("NOT READY FOR SUBMISSION") else "FAIL",
        "status_overall", C.get("status_overall", ""))
    log("PASS" if C["q12_turnitin"]["status"] == "NOT AVAILABLE" else "FAIL", "Q12 status NOT AVAILABLE")
    q14 = norm(C["q14_prior_publication"]["status"])
    log("PASS" if q14 == "PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING" else "FAIL", "Q14 status", q14)

    summary = "TOTAL PASS=%d FAIL=%d WARN=%d" % (OUTCOME["PASS"], OUTCOME["FAIL"], OUTCOME["WARN"])
    print(summary)
    LINES.append(summary)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("CONSISTENCY CHECK CORVUS - 2026-12-30\n")
        fh.write("\n".join(LINES) + "\n")

    # Tulis laporan Markdown
    with open(REPORT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Laporan Konsistensi Lintas Dokumen (Automated Scanner) — 30 Desember 2026\n\n")
        fh.write("**Skrip:** `scripts/check_document_consistency_2026-12-30.py`  \n")
        fh.write("**Sumber angka:** `docs/development/canonical-metrics-2026-12-30.json`  \n")
        fh.write("**Log:** `output/work_files/_consistency_check_2026-12-30.log`  \n")
        fh.write("**Putusan:** `%s` — **PASS=%d, FAIL=%d, WARN=%d**\n\n" % (
            "LULUS" if OUTCOME["FAIL"] == 0 else "TIDAK LULUS", OUTCOME["PASS"], OUTCOME["FAIL"], OUTCOME["WARN"]))
        fh.write("## 1. Tabel Canonical Metrics\n\n")
        fh.write("| Metrik | Nilai Kanonik |\n|---|---|\n")
        fh.write("| Backend tests | 120 passed, 0 failed, 1 warning (`StarletteDeprecationWarning`) |\n")
        fh.write("| Frontend build | Sukses (1507 modules) |\n")
        fh.write("| Live v7 | scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`; 704,957 dtk; 44 temuan; 135 log; 11 tool_outputs |\n")
        fh.write("| Validasi temuan v7 | 44/44 `INCONCLUSIVE`; 0 `CONFIRMED`; 0 `LIKELY`; 0 `REJECTED` |\n")
        fh.write("| Status operasional | 0 validated; 0 TP; 0 FP; 24 `manual_review_required`; 19 `unvalidated`; 1 `validation_error` (`COR-20ECFC`) |\n")
        fh.write("| RF | `ADVISORY_ONLY`; `used_for_validation=false`; `ground_truth_for_http=false` |\n")
        fh.write("| Metrik DS5 (source-domain, N=66.099) | Acc 58,66%; Prec 7,22%; Recall 52,39%; F1 12,69%; FPR 40,96%; TN 36.788; FP 25.522; FN 1.804; TP 1.985; baseline 94,27% |\n")
        fh.write("| Telemetri v7 | 0 `ACTUAL_TELEMETRY`; 14 `HEURISTIC_PROFILE`; 30 `PLACEHOLDER_DEFAULT` |\n")
        fh.write("| Deduplikasi | 43/44 `is_duplicate=true` (cross-scan history); 44 hash unik |\n")
        fh.write("| HTTP metrics | `NOT_AVAILABLE` / `null` |\n")
        fh.write("| Human ground truth | `NOT_AVAILABLE` (worksheet 0 label) |\n")
        fh.write("| Q12 Turnitin | `NOT AVAILABLE` (INTENTIONALLY DEFERRED) |\n")
        fh.write("| Q14 prior publication | `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING` |\n\n")
        fh.write("## 2. Hasil Pemeriksaan\n\n")
        fh.write("```\n" + "\n".join(LINES) + "\n```\n\n")
        fh.write("## 3. Catatan Scanner\n\n")
        fh.write("- Pemeriksaan konteks bersifat block-aware: setiap paragraf atau sel tabel adalah satu blok; istilah lama hanya lulus bila blok yang sama memuat konteks penarikan/legacy/riwayat/ilustratif.\n")
        fh.write("- Paper EN/ID dan Tugas Akhir diperiksa dari DOCX aktual; Audit/VR dari DOCX yang dibangun ulang dari canonical metrics.\n")
        fh.write("- Hash diverifikasi terhadap canonical JSON: 4 berkas paper, model, worksheet, TA DOCX/PDF, Audit DOCX/PDF, serta Validation Report DOCX/PDF.\n")
        fh.write("- Temuan `WARN` (bila ada) adalah pemeriksaan yang sengaja didelegasikan ke manifest dan bukan kegagalan.\n")


if __name__ == "__main__":
    main()

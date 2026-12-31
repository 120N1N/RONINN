# -*- coding: utf-8 -*-
"""Phase 5 local preflight for final PDFs/DOCX (30 Dec 2026). Read-only.

Checks page count, A4 size, embedded fonts, text overflow, empty pages,
DOCX comments/tracked changes, metadata, forbidden names in papers, and
document structure. Produces JSON only; official IEEE PDF eXpress is NOT run.
"""
import hashlib
import json
import os
import re
import sys
import zipfile

import fitz
import docx

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

OUT = r"D:\jurnal\conference\output"
CONF = r"D:\jurnal\conference"
WF = os.path.join(OUT, "work_files")

TARGETS = [
    ("paper_en", os.path.join(OUT, "draft_conference_english.docx"), os.path.join(OUT, "draft_conference_english.pdf"), 6, True),
    ("paper_id", os.path.join(OUT, "draft_conference_indo.docx"), os.path.join(OUT, "draft_conference_indo.pdf"), 6, True),
    ("thesis_ta", os.path.join(CONF, "TA DARREL .docx"), os.path.join(CONF, "TA DARREL .pdf"), None, False),
    ("audit_report", os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.docx"), os.path.join(OUT, "Audit_Klarifikasi_15_Pertanyaan.pdf"), None, False),
    ("validation_report", os.path.join(OUT, "Validation_Report.docx"), os.path.join(OUT, "Validation_Report.pdf"), None, False),
]

FORBIDDEN_PAPER = ["suarapipa", "icsintexa", "uniba-bpn", "icsintexa.uniba-bpn.ac.id"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def check(target):
    key, docx_path, pdf_path, max_pages, is_paper = target
    res = {
        "key": key,
        "docx": docx_path, "pdf": pdf_path,
        "docx_sha256": sha256(docx_path), "pdf_sha256": sha256(pdf_path),
        "docx_size": os.path.getsize(docx_path), "pdf_size": os.path.getsize(pdf_path),
        "checks": {}, "findings": [], "status": "PASS",
    }
    c = res["checks"]

    # DOCX checks
    d = docx.Document(docx_path)
    cp = d.core_properties
    z = zipfile.ZipFile(docx_path)
    xml = z.read("word/document.xml")
    c["docx_comments_xml"] = "word/comments.xml" in z.namelist()
    c["docx_tracked_insertions"] = b"<w:ins " in xml
    c["docx_tracked_deletions"] = b"<w:del " in xml
    c["docx_paragraphs"] = len(d.paragraphs)
    c["docx_tables"] = len(d.tables)
    c["docx_inline_shapes"] = len(d.inline_shapes)
    c["docx_metadata"] = {
        "title": cp.title, "subject": cp.subject, "author": cp.author,
        "last_modified_by": cp.last_modified_by, "category": cp.category,
        "keywords": cp.keywords,
    }
    full_text = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(
        cell.text for t in d.tables for row in t.rows for cell in row.cells)
    res["docx_text_chars"] = len(full_text)
    if c["docx_comments_xml"]:
        res["findings"].append("DOCX contains comments.xml")
    if c["docx_tracked_insertions"] or c["docx_tracked_deletions"]:
        res["findings"].append("DOCX contains tracked changes")

    # PDF checks
    pdf = fitz.open(pdf_path)
    c["pdf_pages"] = pdf.page_count
    c["pdf_empty_pages"] = sum(1 for pg in pdf if not pg.get_text().strip())
    sizes = set()
    margins_ok = True
    bad_blocks = []
    fonts_not_embedded = []
    images_total = 0
    max_overflow = 0.0
    for pno, page in enumerate(pdf, start=1):
        r = page.rect
        sizes.add((round(r.width, 1), round(r.height, 1)))
        # A4 = 595.28 x 841.89 pt
        a4_portrait = abs(r.width - 595.28) <= 2 and abs(r.height - 841.89) <= 2
        a4_landscape = abs(r.width - 841.89) <= 2 and abs(r.height - 595.28) <= 2
        if not (a4_portrait or (a4_landscape and not is_paper and key == "thesis_ta")):
            margins_ok = False
        for f in page.get_fonts(full=False):
            ext = (f[1] or "").strip()
            base = f[3] or f[4]
            if ext in ("", "n/a") or ext.lower() == "none":
                fonts_not_embedded.append((pno, base, ext))
        images_total += len(page.get_images(full=True))
        for b in page.get_text("blocks"):
            x0, y0, x1, y1 = b[:4]
            over = max(0.0, r.x0 - x0, r.y0 - y0, x1 - r.x1, y1 - r.y1)
            if over > 2.0:
                bad_blocks.append((pno, round(over, 1), (b[4] or "")[:60].replace("\n", " ")))
                max_overflow = max(max_overflow, over)
    c["pdf_page_sizes_pt"] = sorted([list(s) for s in sizes])
    c["pdf_a4_all_pages"] = margins_ok
    c["pdf_fonts_not_embedded"] = sorted(set((b, e) for _, b, e in fonts_not_embedded))
    c["pdf_images_total"] = images_total
    c["pdf_blocks_outside_page"] = bad_blocks[:10]
    c["pdf_blocks_outside_count"] = len(bad_blocks)
    c["pdf_max_overflow_pt"] = round(max_overflow, 2)
    meta = pdf.metadata or {}
    c["pdf_metadata"] = {
        "title": meta.get("title"), "author": meta.get("author"), "subject": meta.get("subject"),
        "keywords": meta.get("keywords"), "creator": meta.get("creator"), "producer": meta.get("producer"),
    }
    all_pdf_text = "\n".join(pg.get_text() for pg in pdf)
    res["pdf_text_chars"] = len(all_pdf_text)
    if is_paper:
        # Citation/reference sanity
        docx_has_ref_heading = any(p.text.strip().lower() in ("references", "referensi", "daftar pustaka") for p in d.paragraphs)
        nums = sorted(set(int(m) for m in re.findall(r"\[(\d{1,2})\]", all_pdf_text)))
        c["has_references_section"] = docx_has_ref_heading and 1 in nums and 30 in nums
        c["reference_numbers_in_pdf"] = [n for n in nums if 1 <= n <= 30]
        c["forbidden_name_hits"] = {w: len(re.findall(re.escape(w), all_pdf_text, re.I)) + len(re.findall(re.escape(w), full_text, re.I)) for w in FORBIDDEN_PAPER}
        for w, n in c["forbidden_name_hits"].items():
            if n:
                res["findings"].append("Forbidden name in paper content/text: %s x%d" % (w, n))
        if c["pdf_images_total"] < 3:
            res["findings"].append("Expected >=3 images in paper PDF, found %d" % c["pdf_images_total"])
        if c["docx_tables"] < 3:
            res["findings"].append("Expected >=3 tables in paper DOCX, found %d" % c["docx_tables"])
        if not c["has_references_section"]:
            res["findings"].append("References section not found in paper PDF text")

    if max_pages is not None and pdf.page_count > max_pages:
        res["findings"].append("PDF page count %d exceeds max %d" % (pdf.page_count, max_pages))
    if not margins_ok:
        res["findings"].append("PDF page size is not A4 on all pages: %s" % c["pdf_page_sizes_pt"])
    if c["pdf_empty_pages"]:
        res["findings"].append("PDF has %d empty pages" % c["pdf_empty_pages"])
    if fonts_not_embedded:
        res["findings"].append("Unembedded fonts: %s" % c["pdf_fonts_not_embedded"][:5])
    if bad_blocks:
        res["findings"].append("Text blocks outside page bounds: %d (max %.1f pt)" % (len(bad_blocks), max_overflow))
    if not full_text.strip():
        res["findings"].append("DOCX text empty")

    if res["findings"]:
        res["status"] = "REVIEW"
    pdf.close()
    return res


def main():
    results = [check(t) for t in TARGETS]
    payload = {
        "schema": "phase5-local-pdf-preflight/1.0",
        "generated_at": "2026-12-30",
        "official_pdf_express": "NOT_EXECUTED",
        "official_pdf_express_id": "73781X",
        "edas": "NOT_EXECUTED",
        "edas_id": "N35125",
        "results": results,
    }
    out_json = os.path.join(WF, "_phase5_pdf_preflight_2026-12-30.json")
    with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
    for r in results:
        c = r["checks"]
        print("%-18s status=%s pages=%s empty=%s a4=%s fonts_ok=%s overflow_blocks=%s imgs=%s tables=%s findings=%s" % (
            r["key"], r["status"], c["pdf_pages"], c["pdf_empty_pages"], c["pdf_a4_all_pages"],
            not c["pdf_fonts_not_embedded"], c["pdf_blocks_outside_count"], c["pdf_images_total"],
            c["docx_tables"], r["findings"]))
    print("WROTE", out_json)


if __name__ == "__main__":
    main()

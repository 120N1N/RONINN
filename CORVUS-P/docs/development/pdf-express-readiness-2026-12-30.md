# Phase 3 - IEEE PDF eXpress Readiness (Phase 8)

**Date:** 30 December 2026  
**Conference ID:** `73781X` (from the official ICSINTEXA 2027 homepage)  
**Official PDF eXpress status:** `NOT_EXECUTED`  
**Local preflight result:** `LOCAL STRUCTURAL CHECKS PASSED; OPEN CONTENT/METADATA ISSUES; NOT AN OFFICIAL PDF EXPRESS PASS`

## 1. Scope and Rule

This is a local preflight of the English and Indonesian conference PDFs/DOCX files. No IEEE PDF eXpress login, conversion, compliance check, or submission was run. No PDF eXpress PASS result is claimed. Official compliance can only be established by the author running the manuscript through IEEE PDF eXpress with conference ID `73781X` and retaining the result.

## 2. Local Preflight Results

| Check | English paper | Indonesian paper | Result |
|---|---|---|---|
| PDF page count | 6 | 6 | Within venue maximum of 6 pages |
| Empty pages | 0 | 0 | Pass |
| Page size | A4: 595.32 x 841.92 pt (210 x 297 mm) | A4: 595.32 x 841.92 pt (210 x 297 mm) | Pass |
| DOCX page size/margins | A4; top 9.5 mm, bottom 25.4 mm, left/right 15.8 mm | A4; top 9.5 mm, bottom 25.4 mm, left/right 15.8 mm | Recorded; template/venue acceptance still subject to official check |
| Embedded fonts | 8 font records; all extracted font streams have bytes > 0 | 8 font records; all extracted font streams have bytes > 0 | Pass for local font-embedding check |
| Font families | Times New Roman (regular/bold/italic/bold-italic), Arial/Arial-Italic; subset prefixes `BCD*` | Times New Roman (regular/bold/italic/bold-italic), Arial/Arial-Italic; subset prefixes `BCD*` | Embedded |
| Text outside page | 0 blocks outside page box | 0 blocks outside page box | Pass |
| Text bounding box | x 44.6-552.6 pt; y 28.1-806.1 pt | x 44.6-553.6 pt; y 28.1-806.1 pt | Within A4 page box |
| Images | 3 placements; effective resolution about 199.4-200.0 dpi | 3 placements; effective resolution about 199.4-200.0 dpi | Recorded; visual fidelity should be checked by author |
| Annotations | 0 | 0 | Pass |
| Paragraphs / tables / inline shapes | 100 / 3 / 3 | 100 / 3 / 3 | Matches Phase 2 record |
| Citations | `[1]` through `[30]`, 30 unique, all 30 present | `[1]` through `[30]`, 30 unique, all 30 present | Pass |
| Comments part / comment references | None | None | Pass |
| Tracked changes | 0 `w:ins`; 0 `w:del` | 0 `w:ins`; 0 `w:del` | Pass |
| Hidden text (`w:vanish`) | 0 | 0 | Pass |
| Target/venue in body text | `icsintexa`: 0; `suarapipa`: 0 | `icsintexa`: 0; `suarapipa`: 0 | Pass |
| Core author metadata | Darrel Khayru Adityansah; Rakhmad Maulidi; Dedi Agung Prabowo | Same three authors | Present; identity verification still open |
| Core title | `Multi-Tool Orchestration with Evidence-Based Validation and Advisory Random Forest for Web Security Testing` | `Orkestrasi Multi-Tool dengan Validasi Berbasis Bukti dan Random Forest Advisori untuk Pengujian Keamanan Website` | Present |
| Comments metadata | Empty | Empty | Pass |
| ORCID | None | None | `NOT_AVAILABLE`; Q1 remains partially verified |
| Written-authorization statement | Present: organization granted written authorization; letter held by author and to be attached to thesis appendix | Present: equivalent Indonesian statement | **NOT_VERIFIED** by accessible evidence; see below |
| PDF metadata `subject` | `ICSINTEXA 2027 conference submission candidate` | `Referensi terjemahan paper konferensi ICSINTEXA 2027 (versi Indonesia)` | Venue name appears in metadata although not in body; author decision needed before final conversion |

## 3. Open Issues Before PDF eXpress

1. **Written-authorization statement:** The manuscript states that written authorization exists and is held by the author. The accessible repository contains only an oral attestation; the letter was not found and the attestation scope conflicts with recorded active scans. Resolve the evidence or correct the manuscript through a controlled new version before submitting to PDF eXpress/EDAS.
2. **Metadata subject:** The PDF/DOCX `subject` metadata contains the venue name. Decide whether to clean or normalize metadata before final conversion; any change creates a new document hash and requires re-running preflight and QA.
3. **ORCID/Q1:** No ORCID appears in the paper. If the venue or authors require ORCID, obtain it from the authors and update the manuscript and EDAS metadata consistently.
4. **Visual inspection:** The local checks verify page bounds, embedding, and structure; they do not replace a human visual check of tables, figures, equations, and line breaks in the final PDF.
5. **Official validation:** IEEE PDF eXpress may still flag template, font, margin, PDF/A, or metadata issues not covered by this local check.

## 4. Author Checklist for IEEE PDF eXpress

- [ ] Resolve the written-authorization claim and any metadata/ORCID changes first; rebuild and re-verify the final manuscript hashes if the paper changes.
- [ ] Open `https://ieee-pdf-express.org/` from the official link and create/log in to the author's account.
- [ ] Enter conference ID `73781X` and confirm the conference page matches ICSINTEXA 2027 before uploading.
- [ ] Upload the final English manuscript (the conference requires English; the Indonesian file is a reference translation, not the submission manuscript).
- [ ] Review the PDF eXpress report; correct all errors and repeat until the official result is available.
- [ ] Download and save the passed PDF and the official confirmation/report; record date, filename, and SHA-256 in `docs/development/`.
- [ ] Check the passed PDF again for page count <= 6, embedded fonts, figures/tables, and author metadata.
- [ ] Upload the PDF eXpress-approved file to EDAS only after the administrative blockers are closed.

## 5. Status

| Item | Status |
|---|---|
| Local structural preflight | `PASSED` |
| Local content/evidence issue | `OPEN` - written-authorization claim not verified |
| Local metadata note | `OPEN` - venue name in PDF `subject`; no ORCID |
| Official IEEE PDF eXpress (`73781X`) | `NOT_EXECUTED` |
| Official PDF eXpress result | `NOT_AVAILABLE` - no PASS is claimed |

**Phase 8 conclusion:** the files are locally preflighted for structure and page limits, but **NOT YET READY for official PDF eXpress/EDAS** because the written-authorization statement and administrative evidence remain unresolved, and no official PDF eXpress conversion has been run.

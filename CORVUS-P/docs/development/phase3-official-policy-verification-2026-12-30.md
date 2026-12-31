# Phase 3 - Official Policy and Venue Verification (Phase 4)

**Date of verification:** 30 December 2026  
**Access timestamp recorded during check:** 05:07 UTC (13:07 WITA)  
**Venue:** ICSINTEXA 2027 - The 2027 International Conference on Smart Innovation, Intelligent Networks, Technological Excellence, & Automation  
**Q14 status:** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`  
**Q14 email status:** `AUTHOR ACTION REQUIRED - EMAIL NOT SENT`

## 1. Official Sources Checked

| Source | URL | HTTP / access result | Verified content and limits |
|---|---|---|---|
| ICSINTEXA 2027 homepage | `https://icsintexa.uniba-bpn.ac.id/` | HTTP 200; 141,292 bytes fetched; accessible | Conference identity, IEEE number `73781X`, 14-15 April 2027 hybrid in Balikpapan, original/unpublished requirement, six tracks, important dates, submission method, IEEE template/English/similarity <=30%, registration after acceptance, max 6 pages, PDF eXpress ID `73781X`, submit/upload through EDAS |
| ICSINTEXA contact page | `https://icsintexa.uniba-bpn.ac.id/contact/` | HTTP 200; accessible | Official email `icsintexa@uniba-bpn.ac.id`; WhatsApp `+6285155398890` text only; Universitas Balikpapan address |
| ICSINTEXA important-dates page | `https://icsintexa.uniba-bpn.ac.id/important-dates/` | HTTP 200; server-rendered text contained header/footer/contact only in this check | No separate date table could be extracted from this endpoint; all schedule facts below were verified on the homepage at the same access |
| ICSINTEXA registration page | `https://icsintexa.uniba-bpn.ac.id/registration/` | HTTP 200; server-rendered text contained header/footer/contact only in this check | Fee/registration details were read from the homepage content; no registration or payment was performed |
| WordPress public pages API | `https://icsintexa.uniba-bpn.ac.id/wp-json/wp/v2/pages` | HTTP 200; public page listing | Nine public pages were listed previously (Home, Contact, Registration, Committee, Speakers, Important Dates, About, Home, Privacy Policy); no separate publication-ethics/prior-publication page was found |
| EDAS conference entry | `https://edas.info/N35125` | HTTP 200 but only 260 bytes: JavaScript redirect to `login.php?...&error=No+cookie+set.` | Unauthenticated access did not expose conference/paper details. EDAS content is `NOT_VERIFIED` through this check; no login or submission was attempted |
| IEEE PDF eXpress | `https://ieee-pdf-express.org/` | Public IEEE PDF eXpress landing page accessible | General PDF eXpress information only; conference ID `73781X` was not tested and no conversion was run |
| IEEE author submission policies | `https://conferences.ieeeauthorcenter.ieee.org/author-ethics/guidelines-and-policies/submission-policies/` | Checked 30 December 2026 | General originality/no-duplicate-submission policy; no explicit clause about an unpublished institutional thesis was found on the accessed page |
| IEEE author rights and responsibilities | `https://www.ieee.org/publications/rights/author-rights-responsibilities` | Checked 30 December 2026 | General original-work and prior-publication requirements; no explicit thesis clause found on the accessed page |
| IEEE conference listing linked by venue | `https://conferences.ieee.org/conferences_events/conferences/conferencedetails/73781` | Returned HTTP 404 during the check | IEEE record number `73781X` is displayed on the official ICSINTEXA homepage, but the linked listing URL did not resolve at check time; independent IEEE listing verification remains limited |

## 2. Verified Venue Facts

| Field | Verified value on 30 December 2026 |
|---|---|
| Conference | ICSINTEXA 2027, organized by Universitas Balikpapan |
| Format / location | Hybrid, Balikpapan, East Kalimantan, Indonesia |
| Conference dates | 14-15 April 2027 |
| Full paper deadline | 15 January 2027 |
| Acceptance notification | 15 February 2027 |
| Registration deadline | 1 March 2027 |
| Camera-ready / final manuscript deadline | 10 March 2027 |
| IEEE conference number | `73781X` |
| EDAS entry link | `https://edas.info/N35125` |
| PDF eXpress conference ID | `73781X` |
| Page limit | Maximum 6 pages including figures, tables, and references |
| Format / language | IEEE paper template; written in English |
| Similarity requirement | Does not exceed 30%; final manuscript must remain below 30% after revision |
| Review/submission flow | Submit full paper through EDAS after creating an EDAS account; accepted papers are revised and converted with IEEE PDF eXpress; final manuscript and supporting documents uploaded through EDAS |
| Official contact | `icsintexa@uniba-bpn.ac.id` |

The homepage lists six tracks: Computational Methods and Algorithms; High Performance Computing and Networks; Advanced and Emerging Applications; Software Engineering; Information Technology Evaluation; Human-Computer Interaction. It also lists Cybersecurity within the scope of the call. Track/paper-type selection in EDAS must be confirmed by the author in the logged-in system.

## 3. Q14 Prior-Publication Assessment

The official homepage states that ICSINTEXA 2027 invites "original, unpublished, and high-quality research papers" and requires original/unpublished work. It states the similarity limit and submission process, but **no explicit clause about an unpublished institutional thesis/Tugas Akhir** was found on the public pages checked. General IEEE pages likewise did not provide a thesis-specific answer at the accessed URLs.

Therefore the only defensible public conclusion is:

- Q14 remains `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`.
- No claim is made that the thesis is or is not prior publication.
- An official written answer is required from the organizer.

The four-question draft email remains at `docs/development/author-action-q14-organizer-email-2026-12-30.md`, addressed to `icsintexa@uniba-bpn.ac.id`, with these four points: thesis eligibility, material already in the unpublished thesis, the venue/IEEE definition of prior publication for a thesis, and disclosure/citation requirements. It has **not** been sent by the assistant; its status is:

`AUTHOR ACTION REQUIRED - EMAIL NOT SENT`

After the author sends it, the author must save the sent message and the organizer's official reply in the repository and only then update Q14.

## 4. Phase 4 Conclusion

Official venue dates, format, page limit, similarity threshold, IDs, and contact email were re-verified from the public ICSINTEXA site on 30 December 2026. EDAS details could not be verified unauthenticated because the site requires a login cookie; PDF eXpress was not executed; the IEEE listing URL returned 404. Q14 is unchanged and the organizer email has not been sent.

**Phase 4 status:** `PUBLIC VENUE FACTS VERIFIED; EDAS UNAUTHENTICATED CHECK REDIRECTED; Q14 EMAIL NOT SENT`  
**Q14:** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`

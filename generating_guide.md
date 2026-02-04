# Mock Document Generation Guide

This document defines how to generate realistic mock procurement documents for this repo.
It is intended for coding agents that generate synthetic tender/bid corpora for testing.

## Purpose

- Exercise ingestion/conversion (PDF/DOCX) and later extraction/linking.
- Ensure the portal can create Projects from tender docs and auto-link bids to Projects.

Do NOT generate evaluation/scoring content; the MVP extracts and links only.

## Document Roles

Generate two roles:

1) Tender (Issuing Authority / Government NIT)
2) Bid (Company submission, single combined technical + financial document)

## Folder Layout (expected)

- Tenders: `input/tenders/*.pdf`
- Bids (PDF): `input/bids/pdf/*.pdf`
- Bids (DOCX): `input/bids/docx/*.docx`
- OCR drops (later/manual): `input/ocr/`

Also write a ground-truth index:

- `input/corpus_index.json`

## Required Tender Fields (must never be missing)

Every tender mock MUST include these anchors as explicit labeled lines somewhere in the document:

- `Tender / NIT No.: <ID>`
- `Name of Work: <title>`
- `Issuing Authority: <authority>`
- `Project Location: <location>`
- `Estimated Project Cost: INR <X> Crore (Approx.)`
- `Intended Completion Period: <N> months from the date of issue of Letter of Acceptance`
- `Bid Validity Period: <D> days from the date of bid submission`
- `Last Date & Time of Submission: <DD Month YYYY>, <HH:MM> hrs`
- `Procurement Method: Single-Envelope (Combined Technical and Financial Offer)`

The tender should also include standard legal phrasing (repetitive is realistic):

- Engineer-in-Charge authority clause (interpretation/measurements/acceptance)
- “shall be deemed included” clause
- “right to accept/reject any/all bids without assigning reasons”

Keep eligibility minimal for MVP (avoid detailed turnover/equipment thresholds).

## Required Bid Anchors (must never be missing)

Every bid mock MUST include these anchors somewhere (even if buried in prose):

- `Tender / NIT No.: <ID>` (must match one tender exactly)
- `Bidder: <company legal name>`
- `Bid Validity: <D> days` (or equivalent sentence)
- `Quoted Amount: INR <X> Crore` (unique per company)
- `Completion Period: <N> months` (16-20 months)
- Signature/undertaking language (Authorized Signatory + name/designation blanks)
- Engineer-in-Charge authority acceptance clause
- “deemed included” clause about incidental items and compliance

## “Information-Rich” Content Requirements

Compared to generic proposals, bids must contain realistic technical detail.

At minimum, most bids should include:

- Materials plan: bitumen grade, aggregates, cement grade, steel grade, pipes, geotextile (as applicable)
- Source and approvals: “approved sources”, “mix designs”, “Engineer-in-Charge approval” language
- QA/QC plan: key tests and frequency (at least described; table preferred)
- Methodology: staging/traffic management, parallel fronts, dewatering, utilities coordination
- Safety: barricading, signages, PPE, night work controls
- Assumptions/disclaimers: “subject to site conditions”, “as directed”, “where required”

Avoid being too perfect:

- Allow redundancy and repetition
- Allow uneven section lengths
- Allow minor inconsistencies in ordering

English only.

## Tables (required for realism)

Include tables in a subset of documents.

Tenders:

- Table 1: Key dates (submission deadline, opening, validity)
- Table 2: Indicative materials/specs (item, requirement, reference)

Bids:

At least one of these tables in most bids:

- Materials + tests table (material, spec/grade, tests, frequency)
- Cost summary table (head, amount INR Cr, notes)
- Resource/equipment table (equipment, qty, ownership, deployment notes)

Tables may be imperfect (uneven rows, footnotes).

## Variation Rules

Companies:

- Every bid must be from a different company.
- Every company must have a unique name.
- Every bid must have a unique quoted amount.
- Tone varies per company (formal, bureaucratic, stitched-together, consultant style).

Projects:

- Use 2-4 tender IDs per corpus batch.
- Split bids across tenders; each bid references exactly one tender ID.

Numbers:

- Bid amounts: realistic range INR 170-195 Crore.
- Completion: 16-20 months.
- Bid validity: typically 90-180 days (example uses 120 days).

## Ground Truth Index (`input/corpus_index.json`)

Write a JSON array; each entry must include:

- `doc_role`: `tender` or `bid`
- `path`: repo-relative path
- `tender_id`

For tenders also include:

- `project_title`
- `issuing_authority`
- `project_location`
- `estimated_value_inr_cr`
- `submission_deadline` (YYYY-MM-DD)
- `bid_validity_days`
- `procurement_method`
- `completion_months`

For bids also include:

- `bidder_name`
- `quoted_amount_inr_cr`
- `completion_months`
- `bid_validity_days`

This index is the truth set for later extraction evaluation.

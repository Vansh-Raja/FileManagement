from __future__ import annotations

"""Generate a realistic procurement corpus for MVP testing.

Outputs (default):
- 2 tender PDFs under `input/tenders/`
- 20 bid offers total: 10 PDFs under `input/bids/pdf/` and 10 DOCX under `input/bids/docx/`
- Ground truth index: `input/corpus_index.json`

Docs follow `generating_guide.md`.
"""

import json
import random
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ----------------------------
# Specs
# ----------------------------


@dataclass(frozen=True)
class TenderSpec:
    tender_id: str
    project_title: str
    issuing_authority: str
    project_location: str
    estimated_value_inr_cr: float
    submission_deadline: str  # YYYY-MM-DD
    submission_deadline_human: str
    bid_validity_days: int
    completion_months: int
    procurement_method: str
    issued_date_human: str


@dataclass(frozen=True)
class BidSpec:
    tender: TenderSpec
    bidder_name: str
    quoted_amount_inr_cr: float
    completion_months: int
    bid_validity_days: int
    submission_date_human: str
    doc_format: str  # pdf | docx
    variant: str
    include_tables: bool


def _mkdir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _slug(s: str) -> str:
    out = []
    for ch in s.lower():
        if ch.isalnum():
            out.append(ch)
        elif ch in {" ", "-", "_"}:
            out.append("_")
    slug = "".join(out).strip("_")
    while "__" in slug:
        slug = slug.replace("__", "_")
    return slug or "doc"


def _fmt_cr(x: float) -> str:
    return f"{x:.2f}"


def _long_para(lines: List[str]) -> str:
    # Join sentences into a long, realistic paragraph.
    return " ".join([ln.strip() for ln in lines if ln.strip()]).strip()


# ----------------------------
# Content builders
# ----------------------------


def build_tender_text(spec: TenderSpec) -> Tuple[str, List[List[str]], List[List[str]]]:
    """Return (body_text, key_dates_table, materials_specs_table)."""

    header = "NOTICE INVITING TENDER (NIT)"

    p_overview = _long_para([
        "The issuing authority invites bids from eligible contractors for execution of the above-mentioned Work.",
        "The scope includes survey and setting-out, site establishment, execution of road works, drainage structures, junction improvements,",
        "traffic management and safety under live conditions, testing, documentation, and handover, in accordance with tender conditions,",
        "drawings, specifications, and the Bill of Quantities.",
        "Any omission in descriptions shall not relieve the contractor of responsibility where the Work is clearly implied.",
        "All statutory compliances, including labour laws, safety regulations, and environmental obligations, shall be the responsibility of the contractor",
        "and shall be deemed included in the bid.",
    ])

    p_conditions = _long_para([
        "The Engineer-in-Charge shall be the sole authority for interpretation of tender provisions, measurements, acceptance criteria, and certification of work.",
        "The Employer reserves the right to accept or reject any or all bids without assigning reasons.",
        "Arithmetical corrections, if any, shall be dealt with as per tender provisions.",
        "Submission of a bid shall be deemed acceptance of all tender conditions, including obligations not separately itemised but clearly required",
        "for completion of the Work in all respects.",
    ])

    p_scope = _long_para([
        "Scope of Work (Indicative): The Work shall be executed strictly in accordance with the Notice Inviting Tender, drawings, specifications,",
        "Bill of Quantities, and instructions issued by the Engineer-in-Charge.",
        "The scope includes survey, setting-out and benchmarks; earthwork, subgrade preparation, pavement layers and shoulders;",
        "storm water drains, cross-drainage structures and junction improvements; temporary works; utilities protection/coordination;",
        "traffic management, safety arrangements, and environmental safeguards; quality control testing; as-built records; and final handover.",
    ])

    # Tables
    key_dates_table = [
        ["Item", "Details"],
        ["Last Date & Time of Submission", spec.submission_deadline_human],
        ["Bid Validity Period", f"{spec.bid_validity_days} days from the date of bid submission"],
        ["Intended Completion Period", f"{spec.completion_months} months from the date of issue of Letter of Acceptance"],
        ["Procurement Method", spec.procurement_method],
    ]

    materials_specs_table = [
        ["Component", "Indicative Requirement", "Reference / Notes"],
        ["Bituminous works", "VG-30 bitumen / approved equivalent", "Mix design approval by Engineer-in-Charge"],
        ["Aggregates", "Crushed aggregates conforming to gradation", "Source approval + periodic gradation checks"],
        ["Cement concrete", "OPC 43/53 grade as applicable", "Cube tests as per IS; curing and acceptance"],
        ["Reinforcement", "Fe500/Fe500D (where applicable)", "Mill test certificates; bend/rebend tests"],
        ["Drainage", "RCC/Precast elements as per drawings", "Jointing, line/level, and hydraulic performance"],
        ["Geosynthetics", "Geotextile/geogrid where specified", "Approved make; workmanship and overlap"],
        ["Traffic management", "Barricading, signages, lighting", "Maintain even during non-working hours"],
    ]

    required_fields_block = "\n".join([
        "1. Tender Identification",
        f"Tender / NIT No.: {spec.tender_id}",
        f"Name of Work: {spec.project_title}",
        f"Issuing Authority: {spec.issuing_authority}",
        f"Project Location: {spec.project_location}",
        "Tender Type: Open Tender",
        f"Procurement Method: {spec.procurement_method}",
        "",
        "3. Estimated Project Details",
        f"Estimated Project Cost: INR {_fmt_cr(spec.estimated_value_inr_cr)} Crore (Approx.)",
        f"Intended Completion Period: {spec.completion_months} months from the date of issue of Letter of Acceptance",
        f"Bid Validity Period: {spec.bid_validity_days} days from the date of bid submission",
        "",
        "6. Submission Details",
        "Bid Submission Mode: Online upload through the tender portal",
        "Bid Format: Single combined document containing both technical and financial offer",
        f"Last Date & Time of Submission: {spec.submission_deadline_human}",
        "Opening of Bids: As per tender schedule notified on the portal",
    ])

    body = "\n\n".join([
        header,
        required_fields_block,
        "2. Project Overview",
        p_overview,
        "4. Eligibility & General Conditions (Summary)",
        p_conditions,
        "5. Scope of Work (Indicative)",
        p_scope,
        "7. Evaluation & Award",
        "Bids shall be evaluated in accordance with the tender conditions. The Employer reserves the right to accept or reject any or all bids without assigning reasons.",
        "",
        "8. Important Notes",
        "Submission of a bid shall be deemed acceptance of all tender conditions. The original tender document, corrigenda, and addenda issued through the portal shall be treated as part of this tender.",
        "",
        f"Issued by: {spec.issuing_authority}",
        "Public Works Department",
        f"Date: {spec.issued_date_human}",
    ])

    return body, key_dates_table, materials_specs_table


def build_bid_blocks(spec: BidSpec) -> Dict[str, Any]:
    """Return a structured representation usable for both PDF and DOCX."""
    r = random.Random(_slug(spec.bidder_name) + "::" + spec.variant)

    # Shared anchors
    cover = _long_para([
        f"We, {spec.bidder_name}, hereby submit our tender for the above-mentioned Work in accordance with the Notice Inviting Tender, drawings, specifications, Bill of Quantities,",
        "and instructions issued by the department, including all corrigenda. We confirm that we have examined the tender conditions in full and accept the same without deviation.",
        "We understand that the Engineer-in-Charge shall be the authority for interpretation of tender provisions, measurements, acceptance criteria and certification of work.",
        "We acknowledge that omissions in descriptions do not reduce the Contractor’s responsibility where the Work is clearly implied by the tender documents.",
        "All obligations necessary for completion of the Work in all respects, including site establishment, temporary works, traffic management, safety provisions, testing, documentation,",
        "statutory compliances and coordination with local authorities, shall be deemed included in our rates and programme even if not separately mentioned.",
    ])

    # Rich technical content
    materials_para = _long_para([
        "Materials and Approvals: We propose to use approved sources for aggregates and sand, and to submit source test reports for Engineer-in-Charge approval prior to bulk procurement.",
        "For bituminous works, VG-30 bitumen (or approved equivalent) shall be used with mix design approval and controlled production to maintain gradation, bitumen content and temperature window.",
        "Concrete (where required) shall use OPC 43/53 grade as applicable with documented batching controls, cube strength monitoring, and curing discipline as per relevant IS provisions.",
        "Geosynthetics, if specified in drawings/BOQ, shall be from approved makes with proper overlap and workmanship controls, and the same shall be deemed included where clearly implied.",
    ])

    qa_para = _long_para([
        "Quality Assurance: A Quality Assurance Plan shall be submitted at mobilisation for approval. Hold points shall be respected and no activity shall proceed without clearance where specified.",
        "Routine testing shall include field density for earthwork/GSB/WMM, gradation checks for aggregates, cube strength for concrete, and thickness/level checks for finished layers.",
        "Calibration records for equipment and measuring instruments shall be maintained, and test results shall be recorded lot-wise to avoid rework at later stages.",
    ])

    methodology_para = _long_para([
        "Execution Approach: Mobilisation shall commence with joint survey, establishment of benchmarks and approvals. Plant, manpower and site offices shall be mobilised in phases to suit availability of work fronts.",
        "We propose to work in parallel fronts where feasible to optimise time, subject to site conditions and approvals. Temporary diversions, dewatering and access management shall be maintained throughout the Work and treated as production enablers.",
        "Night work, if required, shall be undertaken only after necessary safety approvals and adequate lighting arrangements. Utilities protection/coordination shall be undertaken as directed by the Engineer-in-Charge.",
    ])

    safety_para = _long_para([
        "Safety and Traffic Management: Barricading, signages, PPE compliance and lighting arrangements shall be maintained even during non-working hours.",
        "Daily safety briefings and incident reporting shall be enforced. We will coordinate with local authorities where required and will not compromise safety to recover time.",
    ])

    assumptions = _long_para([
        "Assumptions / Notes: This offer is submitted as a single combined technical and financial bid. Programme and productivity assumptions are subject to timely handover of work fronts and approvals as per tender conditions.",
        "Any minor variations arising from site conditions or utilities shall be handled as per contract provisions and directions of the Engineer-in-Charge.",
    ])

    financial_para = _long_para([
        f"We offer to execute and complete the above Work for a total tendered amount of INR {_fmt_cr(spec.quoted_amount_inr_cr)} Crore.",
        "The quoted amount includes site establishment, temporary works, traffic management, safety arrangements, testing, documentation and statutory compliances.",
        "Where contractual price adjustment is applicable, the same shall be as per the contract; otherwise the rates shall remain firm.",
        "We acknowledge that arithmetical corrections, if any, shall be dealt with as per tender provisions and we agree to honour the corrected tendered rates.",
    ])

    general_info = "\n".join([
        f"Name of Work: {spec.tender.project_title}",
        f"Tender / NIT No.: {spec.tender.tender_id}",
        f"Bidder: {spec.bidder_name}",
        f"Registered Office: {spec.tender.project_location}",
        f"Bid Submission Date: {spec.submission_date_human}",
        f"Bid Validity: Our offer shall remain valid for {spec.bid_validity_days} days from the date of submission",
    ])

    # Tables
    materials_table = [
        ["Material/Item", "Spec/Grade", "Key Tests", "Frequency (Indicative)"],
        ["Subgrade/Embankment", "As per tender specs", "Field density, moisture", "Per lot / daily"],
        ["GSB/WMM", "Approved gradation", "Gradation, field density", "Per 400-800 sqm"],
        ["Bituminous layers", "VG-30 + approved mix", "Bitumen content, gradation, temp", "Per batch / daily"],
        ["Concrete (where required)", "OPC 43/53 + design mix", "Slump, cube strength", "Per pour / per 30 m3"],
    ]

    cost_table = [
        ["Cost Head", "Amount (INR Cr)", "Notes"],
        ["Preliminaries & site establishment", f"{spec.quoted_amount_inr_cr * 0.06:.2f}", "Temporary works, mobilisation"],
        ["Earthwork + pavement layers", f"{spec.quoted_amount_inr_cr * 0.62:.2f}", "Includes layers and compaction"],
        ["Drainage + junction improvements", f"{spec.quoted_amount_inr_cr * 0.22:.2f}", "As per BOQ/drawings"],
        ["Traffic management + safety + QA", f"{spec.quoted_amount_inr_cr * 0.10:.2f}", "Deemed included"],
    ]

    signature_block = "\n".join([
        "Yours faithfully,",
        f"For {spec.bidder_name}",
        "Authorized Signatory",
        "Name: ____________________",
        "Designation: ____________________",
        "Date & Place: ____________________",
        "(Digital Signature applied)",
    ])

    # Variants: reorder sections and decide which table(s) appear.
    sections: List[Tuple[str, str]] = []
    tables: List[Tuple[str, List[List[str]]]] = []

    if spec.variant == "clean_structured":
        sections = [
            ("Covering Letter", cover),
            ("General Information", general_info),
            ("Understanding of Scope", _long_para([
                "We understand that the Work is to be executed strictly as per the tender documents and includes all preparatory, execution and finishing items necessary for completion.",
                "Measurements and acceptance shall be as per applicable specifications, and work shall proceed only after inspection and approval at defined hold points.",
                "Where drawings and tender clauses distribute responsibilities across sections, the combined intent shall be followed without seeking exclusion on technical grounds.",
            ])),
            ("Execution Approach (Indicative)", methodology_para),
            ("Materials, QA/QC and Compliance", materials_para + " " + qa_para),
            ("Safety", safety_para),
            ("Financial Offer", financial_para + f" Completion Period: {spec.completion_months} months from the date of issue of Letter of Acceptance / effective date as per contract."),
            ("Declaration / Undertaking", _long_para([
                f"We, {spec.bidder_name}, hereby declare that the information furnished in this submission is true and correct to the best of our knowledge.",
                "We confirm that we are not under debarment or blacklisting by any government or public authority and that there is no conflict of interest affecting this tender.",
                "If awarded, we undertake to mobilise resources promptly, commence work as directed, and maintain records suitable for inspection, measurement and billing.",
                "We undertake to abide by the tender conditions and accept the Engineer-in-Charge’s interpretation and measurement rules.",
            ]) + "\n\n" + signature_block),
        ]
        if spec.include_tables:
            tables = [("Materials & Tests (Indicative)", materials_table), ("Cost Summary (Indicative)", cost_table)]

    elif spec.variant == "bureaucratic_dense":
        dense_para = _long_para([
            cover,
            "This submission is made with full knowledge that the Employer may accept or reject any tender without assigning reasons and that no claim shall be admissible on account of such decision.",
            "All items necessary for completion in all respects shall be deemed included in our offer, notwithstanding any omission in descriptions.",
            "We reiterate that the Engineer-in-Charge shall be the sole authority for interpretation of tender provisions, measurements and acceptance criteria.",
        ])
        sections = [
            ("Covering Letter", dense_para),
            ("General Information", general_info),
            ("Scope and Method", _long_para([materials_para, methodology_para, qa_para, safety_para])),
            ("Financial Offer", financial_para + f" Completion Period: {spec.completion_months} months."),
            ("Undertaking", _long_para([
                f"We, {spec.bidder_name}, hereby declare the submission to be true and correct and undertake compliance with statutory obligations which shall be deemed included.",
                "We accept tender conditions without deviation and shall furnish required securities if awarded.",
            ]) + "\n\n" + signature_block),
        ]
        if spec.include_tables:
            tables = [("Cost Summary (Indicative)", cost_table)]

    elif spec.variant == "messy_stitched":
        stitched_note = _long_para([
            "Submission Note: This bid has been compiled from internal drafts and attachments over time.",
            "Where wording differs slightly across sections, the tender conditions and BOQ shall prevail.",
            "Any assumptions stated are for planning clarity and shall be dealt with under contract provisions.",
        ])
        sections = [
            ("Submission Note", stitched_note),
            ("General Information", general_info),
            ("Covering Letter", cover),
            ("Execution Plan", methodology_para),
            ("Materials and Testing", materials_para + " " + qa_para),
            ("Assumptions", assumptions),
            ("Financials", financial_para + f" Completion Period: {spec.completion_months} months."),
            ("Declaration", _long_para([
                "We accept the tender conditions and will comply with instructions of the Engineer-in-Charge.",
                "We will arrange labour licences, insurance, safety measures and all compliances as required.",
            ]) + "\n\n" + signature_block),
        ]
        if spec.include_tables:
            # sometimes only one table
            tables = [("Materials & Tests (Indicative)", materials_table)]

    else:  # consultant_narrative
        narrative = _long_para([
            "We submit this combined technical and financial offer with the intent to deliver measurable outcomes under live constraints.",
            "In similar public works, schedule risk is driven by interfaces, approvals and supply consistency, therefore our approach is centred on early approvals,",
            "a disciplined QA/QC gate plan, and clear decision cadence with the Engineer-in-Charge.",
            "We have included the practical cost of safety under traffic and documentation rigor, and the same shall be deemed included in our offer.",
        ])
        sections = [
            ("Letter of Transmittal", narrative + "\n\n" + cover),
            ("General Information", general_info),
            ("Understanding of Scope", _long_para(["The Work requires integrated delivery of road works, drainage, junction improvements and allied works with strict acceptance criteria.", "We will follow the combined intent of drawings, BOQ and tender clauses without seeking exclusion on technical grounds."])),
            ("Delivery Methodology", methodology_para),
            ("Materials and QA/QC", materials_para + " " + qa_para),
            ("Safety and Interfaces", safety_para + " " + assumptions),
            ("Commercial Offer", financial_para + f" Completion Period: {spec.completion_months} months."),
            ("Undertaking", _long_para([
                f"We, {spec.bidder_name}, confirm that this submission is complete and that we shall comply with tender conditions and statutory requirements.",
                "We accept the Engineer-in-Charge’s authority for interpretation and measurements.",
            ]) + "\n\n" + signature_block),
        ]
        if spec.include_tables and r.random() < 0.6:
            tables = [("Materials & Tests (Indicative)", materials_table)]
        elif spec.include_tables:
            tables = [("Cost Summary (Indicative)", cost_table)]

    return {
        "title": f"Bid Offer (Combined Technical + Financial) - {spec.bidder_name}",
        "tender_id": spec.tender.tender_id,
        "bidder": spec.bidder_name,
        "quoted_amount_inr_cr": _fmt_cr(spec.quoted_amount_inr_cr),
        "completion_months": spec.completion_months,
        "bid_validity_days": spec.bid_validity_days,
        "sections": sections,
        "tables": tables,
    }


# ----------------------------
# Writers
# ----------------------------


def write_pdf(path: Path, title: str, sections: List[Tuple[str, str]], tables: List[Tuple[str, List[List[str]]]]) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib import colors

    styles = getSampleStyleSheet()
    base = ParagraphStyle(
        "Base",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=14,
        spaceBefore=0,
        spaceAfter=6,
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=16,
        spaceBefore=0,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=14,
        spaceBefore=10,
        spaceAfter=4,
    )

    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=title,
    )

    story: list[Any] = []
    story.append(Paragraph(title, h1))
    story.append(Spacer(1, 4))

    blocks_written = 0
    for sec_title, sec_body in sections:
        story.append(Paragraph(sec_title, h2))
        txt = (sec_body or "").replace("\n", "<br/>\n")
        story.append(Paragraph(txt, base))
        story.append(Spacer(1, 6))
        blocks_written += 1
        if blocks_written in {4, 7}:
            story.append(PageBreak())

    for tbl_title, rows in tables:
        story.append(Paragraph(tbl_title, h2))
        t = Table(rows, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 10))

    doc.build(story)


def write_tender_pdf(path: Path, spec: TenderSpec) -> None:
    body, key_dates_table, materials_table = build_tender_text(spec)
    title = f"Tender Offer (NIT) - {spec.tender_id}"

    # Split body into sections by headings to avoid one massive PDF paragraph.
    sections: List[Tuple[str, str]] = [
        ("NOTICE INVITING TENDER (NIT)", body),
    ]
    tables = [("Key Dates", key_dates_table), ("Indicative Materials / Specifications", materials_table)]
    write_pdf(path, title, sections, tables)


def write_bid_pdf(path: Path, spec: BidSpec) -> None:
    blocks = build_bid_blocks(spec)
    # Place tables roughly mid-document to mimic real submissions.
    sections = blocks["sections"]
    tables = blocks["tables"]
    write_pdf(path, blocks["title"], sections, tables)


def write_docx(path: Path, title: str, sections: List[Tuple[str, str]], tables: List[Tuple[str, List[List[str]]]], header: Optional[str] = None, footer: Optional[str] = None) -> None:
    import docx

    d = docx.Document()

    if header or footer:
        sec = d.sections[0]
        if header:
            p = sec.header.paragraphs[0] if sec.header.paragraphs else sec.header.add_paragraph()
            p.text = header
        if footer:
            p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
            p.text = footer

    d.add_heading(title, level=1)

    for sec_title, sec_body in sections:
        d.add_heading(sec_title, level=2)
        d.add_paragraph(sec_body)

    for tbl_title, rows in tables:
        d.add_heading(tbl_title, level=2)
        cols = max(len(r) for r in rows) if rows else 0
        if cols <= 0:
            continue
        t = d.add_table(rows=len(rows), cols=cols)
        t.style = "Table Grid"
        for r_i, row in enumerate(rows):
            for c_i in range(cols):
                t.cell(r_i, c_i).text = str(row[c_i] if c_i < len(row) else "")

    d.save(str(path))


def write_bid_docx(path: Path, spec: BidSpec) -> None:
    blocks = build_bid_blocks(spec)
    header = None
    footer = None
    if spec.variant in {"clean_structured", "consultant_narrative"}:
        header = f"{spec.bidder_name} - Bid Submission"
        footer = f"Tender: {spec.tender.tender_id}"
    write_docx(path, blocks["title"], blocks["sections"], blocks["tables"], header=header, footer=footer)


# ----------------------------
# Corpus assembly
# ----------------------------


def build_tenders() -> List[TenderSpec]:
    return [
        TenderSpec(
            tender_id="NIT-PWD-ROAD-2026-015",
            project_title="Construction of 4-Lane Urban Arterial Road from Km 1+000 to Km 7+450, including storm water drainage, junction improvements and allied works",
            issuing_authority="Office of the Executive Engineer (Procurement)",
            project_location="Hyderabad Urban Area, Telangana",
            estimated_value_inr_cr=182.00,
            submission_deadline="2026-02-12",
            submission_deadline_human="12 February 2026, 15:00 hrs",
            bid_validity_days=120,
            completion_months=18,
            procurement_method="Single-Envelope (Combined Technical and Financial Offer)",
            issued_date_human="18 January 2026",
        ),
        TenderSpec(
            tender_id="NIT-PWD-ROAD-2026-016",
            project_title="Upgradation and strengthening of existing 4-Lane corridor from Km 9+750 to Km 16+300, including drainage rehabilitation, median works and allied items",
            issuing_authority="Office of the Executive Engineer (Procurement)",
            project_location="Secunderabad Urban Area, Telangana",
            estimated_value_inr_cr=187.50,
            submission_deadline="2026-02-15",
            submission_deadline_human="15 February 2026, 15:00 hrs",
            bid_validity_days=120,
            completion_months=19,
            procurement_method="Single-Envelope (Combined Technical and Financial Offer)",
            issued_date_human="20 January 2026",
        ),
    ]


def build_companies() -> List[str]:
    return [
        "Suryodaya Infraworks Pvt. Ltd.",
        "Kaveri BuildTech & Engineers LLP",
        "Navchetana Civil Consortium",
        "Aranya Project Advisors India Pvt. Ltd.",
        "Pragati Constructions & Utilities Ltd.",
        "Vardhan EPC Solutions Pvt. Ltd.",
        "Meghna Ridge Infrastructure Pvt. Ltd.",
        "Dakshin Meridian Contractors LLP",
        "Rohini Riverfront Engineering Co.",
        "Sapphire Anant Infra Pvt. Ltd.",
        "Himalaya Crest Projects LLP",
        "Narmada Axis Builders Pvt. Ltd.",
        "Coastal Linkworks India Ltd.",
        "Shakti Sankalp Engineering Pvt. Ltd.",
        "Ujjwal Bharat Infratech LLP",
        "GangaKshetra Works Pvt. Ltd.",
        "Triveni Site Services LLP",
        "Satpura Field Engineers Pvt. Ltd.",
        "Eastline Civil Works Co.",
        "Sudarshan Roadcraft LLP",
    ]


def generate_corpus(root: Path) -> Path:
    tenders_dir = root / "tenders"
    bids_pdf_dir = root / "bids" / "pdf"
    bids_docx_dir = root / "bids" / "docx"
    ocr_dir = root / "ocr"
    for d in [tenders_dir, bids_pdf_dir, bids_docx_dir, ocr_dir / "pdfs", ocr_dir / "zips", ocr_dir / "images"]:
        _mkdir(d)

    tenders = build_tenders()
    companies = build_companies()
    if len(companies) != 20:
        raise RuntimeError("Expected exactly 20 unique companies")

    # Unique quotes across 20 bids (170-195 Cr)
    quotes = [
        170.40,
        171.85,
        172.95,
        173.40,
        174.60,
        175.60,
        176.25,
        177.15,
        178.65,
        179.95,
        180.10,
        181.70,
        182.45,
        183.30,
        184.55,
        185.05,
        186.90,
        188.35,
        189.20,
        193.10,
    ]
    if len(set(quotes)) != 20:
        raise RuntimeError("Quoted amounts must be unique")

    variants = ["clean_structured", "bureaucratic_dense", "messy_stitched", "consultant_narrative"]
    submission_dates = [
        "02 February 2026",
        "03 February 2026",
        "04 February 2026",
        "05 February 2026",
    ]

    # Split bids across tenders: 10 + 10
    bids: List[BidSpec] = []
    for i, company in enumerate(companies):
        tender = tenders[0] if i < 10 else tenders[1]
        doc_format = "pdf" if (i % 2 == 0) else "docx"  # 10 pdf + 10 docx overall
        variant = variants[i % len(variants)]
        include_tables = (i % 3 != 0)  # most bids include tables
        completion_months = 16 + (i % 5)  # 16-20
        bids.append(
            BidSpec(
                tender=tender,
                bidder_name=company,
                quoted_amount_inr_cr=quotes[i],
                completion_months=completion_months,
                bid_validity_days=tender.bid_validity_days,
                submission_date_human=submission_dates[i % len(submission_dates)],
                doc_format=doc_format,
                variant=variant,
                include_tables=include_tables,
            )
        )

    # Write tenders
    index: List[Dict[str, Any]] = []
    for t in tenders:
        tender_path = tenders_dir / f"tender_{t.tender_id}_{_slug(t.project_location.split(',')[0])}.pdf"
        write_tender_pdf(tender_path, t)
        index.append(
            {
                "doc_role": "tender",
                "path": str(tender_path.as_posix()),
                "tender_id": t.tender_id,
                "project_title": t.project_title,
                "issuing_authority": t.issuing_authority,
                "project_location": t.project_location,
                "estimated_value_inr_cr": t.estimated_value_inr_cr,
                "submission_deadline": t.submission_deadline,
                "bid_validity_days": t.bid_validity_days,
                "procurement_method": t.procurement_method,
                "completion_months": t.completion_months,
            }
        )

    # Write bids
    for b in bids:
        company_slug = _slug(b.bidder_name)
        if b.doc_format == "pdf":
            out = bids_pdf_dir / f"bid_{b.tender.tender_id}_{company_slug}.pdf"
            write_bid_pdf(out, b)
        else:
            out = bids_docx_dir / f"bid_{b.tender.tender_id}_{company_slug}.docx"
            write_bid_docx(out, b)

        index.append(
            {
                "doc_role": "bid",
                "path": str(out.as_posix()),
                "tender_id": b.tender.tender_id,
                "bidder_name": b.bidder_name,
                "quoted_amount_inr_cr": b.quoted_amount_inr_cr,
                "completion_months": b.completion_months,
                "bid_validity_days": b.bid_validity_days,
                "variant": b.variant,
                "format": b.doc_format,
                "has_tables": b.include_tables,
            }
        )

    idx_path = root / "corpus_index.json"
    idx_path.write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return idx_path


def main() -> None:
    root = Path("input")
    _mkdir(root)
    idx = generate_corpus(root)
    print(f"Generated corpus index: {idx}")


if __name__ == "__main__":
    main()

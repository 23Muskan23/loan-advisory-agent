"""
Generates a small set of realistic, synthetic loan-policy PDF documents.
These act as the knowledge base for the RAG pipeline. Content is entirely
synthetic (invented institution: "Nova Bank") and safe to use for demos.

Run:
    python generate_synthetic_docs.py
Outputs PDFs into ../data/raw_docs/
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
)

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw_docs")
os.makedirs(OUT_DIR, exist_ok=True)

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="DocTitle", fontSize=20, leading=24, spaceAfter=16, textColor=colors.HexColor("#1a2b4c")))
styles.add(ParagraphStyle(name="SectionHeading", fontSize=13, leading=16, spaceBefore=14, spaceAfter=6, textColor=colors.HexColor("#1a2b4c")))
styles.add(ParagraphStyle(name="Body", fontSize=10.2, leading=15))
styles.add(ParagraphStyle(name="Clause", fontSize=10.2, leading=15, leftIndent=14))


def build_pdf(filename, title, sections):
    path = os.path.join(OUT_DIR, filename)
    doc = SimpleDocTemplate(path, pagesize=letter,
                             topMargin=0.9 * inch, bottomMargin=0.9 * inch,
                             leftMargin=0.8 * inch, rightMargin=0.8 * inch)
    story = [Paragraph(title, styles["DocTitle"])]
    story.append(Paragraph("Nova Bank &mdash; Internal Lending Policy Document (Synthetic / For Demo Use Only)", styles["Body"]))
    story.append(Spacer(1, 14))

    for heading, body in sections:
        if heading:
            story.append(Paragraph(heading, styles["SectionHeading"]))
        if isinstance(body, list):
            for row in body:
                story.append(Paragraph(row, styles["Clause"]))
        elif isinstance(body, Table):
            story.append(body)
        else:
            story.append(Paragraph(body, styles["Body"]))
        story.append(Spacer(1, 4))

    doc.build(story)
    print(f"Created {path}")


def make_table(data, col_widths=None):
    t = Table(data, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a2b4c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4f8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


# ---------------------------------------------------------------------------
# 1. Personal Loan Policy
# ---------------------------------------------------------------------------
personal_loan_sections = [
    ("1. Product Overview",
     "Nova Bank Personal Loans are unsecured loans extended to salaried and self-employed "
     "individuals for personal use, including medical expenses, travel, wedding costs, "
     "home renovation, and debt consolidation. No collateral or guarantor is required."),

    ("2. Eligibility Criteria", [
        "2.1 Applicant must be an Indian resident aged between 21 and 60 years at loan maturity.",
        "2.2 Minimum net monthly income of INR 25,000 for salaried applicants in metro cities, "
        "and INR 20,000 in non-metro cities.",
        "2.3 Self-employed applicants must show a minimum annual net profit of INR 3,00,000 "
        "as per the last two years' Income Tax Returns.",
        "2.4 Applicant must have completed at least 1 year in current employment and 2 years "
        "of total work experience (salaried); self-employed applicants must have at least "
        "3 years of business continuity.",
        "2.5 Minimum CIBIL score of 700 is required. Applicants with a score between 650 and "
        "699 may be considered at higher interest rates subject to additional documentation.",
        "2.6 Existing EMI obligations (including the proposed loan) must not exceed 50% of "
        "net monthly income (Fixed Obligation to Income Ratio, FOIR).",
    ]),

    ("3. Loan Amount, Tenure and Interest Rate",
     make_table([
         ["Parameter", "Details"],
         ["Loan Amount", "INR 50,000 to INR 25,00,000"],
         ["Tenure", "12 to 60 months"],
         ["Interest Rate (Salaried)", "10.50% to 16.00% p.a. (reducing balance)"],
         ["Interest Rate (Self-Employed)", "11.50% to 18.00% p.a. (reducing balance)"],
         ["Processing Fee", "Up to 2.5% of loan amount + applicable GST"],
     ], col_widths=[190, 260])),

    ("4. Required Documents", [
        "4.1 Identity proof: PAN Card and Aadhaar Card / Passport / Voter ID.",
        "4.2 Address proof: Utility bill, rental agreement, or Aadhaar (not older than 3 months).",
        "4.3 Income proof (salaried): Last 3 months' salary slips and last 6 months' bank statement.",
        "4.4 Income proof (self-employed): Last 2 years' ITR, computation of income, and "
        "last 12 months' bank statement of the business account.",
        "4.5 One recent passport-size photograph.",
    ]),

    ("5. Prepayment and Foreclosure",
     "5.1 Part-prepayment is allowed after 12 EMIs have been paid, subject to a minimum "
     "prepayment amount of 25% of the outstanding principal. A prepayment charge of 2% "
     "of the prepaid amount applies for fixed-rate loans; floating-rate loans to individual "
     "borrowers carry no prepayment charge. 5.2 Full foreclosure is permitted any time after "
     "6 EMIs with a foreclosure charge of 3% of the outstanding principal (waived for "
     "floating-rate loans to individual, non-business borrowers)."),

    ("6. Late Payment and Default",
     "6.1 A late payment fee of 2% per month on the overdue EMI amount is levied if payment "
     "is not received within 3 days of the due date. 6.2 Loans overdue by more than 90 days "
     "are classified as Non-Performing Assets (NPA) as per RBI guidelines, and recovery "
     "proceedings may be initiated."),
]

# ---------------------------------------------------------------------------
# 2. Home Loan Policy
# ---------------------------------------------------------------------------
home_loan_sections = [
    ("1. Product Overview",
     "Nova Bank Home Loans finance the purchase, construction, extension, or renovation of "
     "residential property. Loans are secured by a mortgage over the property being financed."),

    ("2. Eligibility Criteria", [
        "2.1 Applicant age: 23 to 65 years at the time of loan maturity for salaried applicants; "
        "23 to 70 years for self-employed applicants.",
        "2.2 Minimum net monthly income of INR 30,000 (salaried) or minimum annual net profit "
        "of INR 4,00,000 (self-employed).",
        "2.3 Minimum CIBIL score of 700. A co-applicant with a stronger credit profile may be "
        "added to improve loan eligibility.",
        "2.4 Loan-to-Value (LTV) ratio: up to 90% of property value for loans up to INR 30 lakh, "
        "up to 80% for loans between INR 30 lakh and INR 75 lakh, and up to 75% for loans "
        "above INR 75 lakh, as per RBI-mandated LTV norms.",
        "2.5 Total EMI obligations (including proposed home loan) must not exceed 55% of net "
        "monthly income.",
        "2.6 Property must be free of legal disputes and located within municipal limits "
        "approved by Nova Bank's technical and legal valuation team.",
    ]),

    ("3. Loan Amount, Tenure and Interest Rate",
     make_table([
         ["Parameter", "Details"],
         ["Loan Amount", "INR 5,00,000 to INR 5,00,00,000"],
         ["Tenure", "Up to 30 years (subject to applicant age at maturity)"],
         ["Interest Rate (Salaried)", "8.35% to 9.75% p.a. (floating, linked to Repo Rate)"],
         ["Interest Rate (Self-Employed)", "8.60% to 10.25% p.a. (floating)"],
         ["Processing Fee", "0.50% of loan amount (min INR 3,000, max INR 15,000) + GST"],
     ], col_widths=[190, 260])),

    ("4. Required Documents", [
        "4.1 KYC documents: PAN, Aadhaar, address proof.",
        "4.2 Income documents as applicable to salaried/self-employed category (same as "
        "Personal Loan Policy Section 4.3-4.4).",
        "4.3 Property documents: Title deed, encumbrance certificate, approved building plan, "
        "and No Objection Certificate (NOC) from the builder/society.",
        "4.4 Bank statements for the last 6 months reflecting the source of the down payment.",
    ]),

    ("5. Tax Benefits (Informational)",
     "Borrowers may be eligible for tax deductions under Section 80C (principal repayment, "
     "up to INR 1,50,000 per year) and Section 24(b) (interest paid, up to INR 2,00,000 per "
     "year for self-occupied property) of the Income Tax Act. This is general information "
     "and not tax advice; applicants should consult a tax professional."),

    ("6. Prepayment and Foreclosure",
     "6.1 No prepayment or foreclosure charges apply on floating-rate home loans extended to "
     "individual borrowers, as per RBI guidelines. 6.2 Fixed-rate home loans attract a "
     "foreclosure charge of 2% of the outstanding principal if foreclosed within 3 years, "
     "reducing to 1% thereafter."),
]

# ---------------------------------------------------------------------------
# 3. Auto (Car) Loan Policy
# ---------------------------------------------------------------------------
auto_loan_sections = [
    ("1. Product Overview",
     "Nova Bank Auto Loans finance the purchase of new and used passenger vehicles. The "
     "vehicle is hypothecated to Nova Bank until the loan is fully repaid."),

    ("2. Eligibility Criteria", [
        "2.1 Applicant age: 21 to 65 years at loan maturity.",
        "2.2 Minimum net monthly income of INR 20,000 (salaried) or minimum annual net "
        "profit of INR 2,50,000 (self-employed).",
        "2.3 Minimum CIBIL score of 680.",
        "2.4 For used vehicles, the vehicle age at loan maturity must not exceed 8 years "
        "from the date of original registration.",
    ]),

    ("3. Loan Amount, Tenure and Interest Rate",
     make_table([
         ["Parameter", "New Vehicle", "Used Vehicle"],
         ["Loan Amount", "Up to 90% of on-road price", "Up to 75% of assessed value"],
         ["Tenure", "12 to 84 months", "12 to 60 months"],
         ["Interest Rate", "8.75% to 11.50% p.a.", "12.00% to 15.50% p.a."],
         ["Processing Fee", "1% of loan amount + GST", "1.5% of loan amount + GST"],
     ], col_widths=[150, 155, 155])),

    ("4. Required Documents", [
        "4.1 KYC and income documents as per standard Nova Bank requirements.",
        "4.2 Vehicle quotation / proforma invoice from an authorized dealer (new vehicles).",
        "4.3 Valuation report and RC copy for used vehicles, along with previous loan "
        "closure NOC if applicable.",
    ]),

    ("5. Prepayment and Foreclosure",
     "Foreclosure is permitted after 6 EMIs with a charge of 5% of the outstanding principal "
     "for new vehicle loans and 4% for used vehicle loans."),
]

# ---------------------------------------------------------------------------
# 4. EMI Calculation & General Loan Rules
# ---------------------------------------------------------------------------
emi_sections = [
    ("1. EMI Calculation Methodology",
     "Nova Bank calculates the Equated Monthly Instalment (EMI) using the reducing balance "
     "method with the standard amortization formula:"),

    ("", "EMI = [P x R x (1+R)^N] / [(1+R)^N - 1]"),

    ("", [
        "Where P = Principal loan amount, R = monthly interest rate (annual rate / 12 / 100), "
        "and N = loan tenure in months.",
        "Example: For a loan of INR 5,00,000 at 12% p.a. annual interest over 60 months, the "
        "monthly rate R = 0.01, and the resulting EMI is approximately INR 11,122.",
    ]),

    ("2. Fixed vs Floating Interest Rate",
     "2.1 Fixed-rate loans carry an interest rate that remains constant for the entire "
     "tenure, offering payment predictability but typically at a 0.5%-1% premium over "
     "floating rates. 2.2 Floating-rate loans are linked to Nova Bank's Repo Linked "
     "Lending Rate (RLLR) and are reset quarterly; EMI or tenure may change when the "
     "RLLR changes."),

    ("3. Credit Score (CIBIL) Guidance", [
        "3.1 750 and above: Eligible for the best available interest rates across all products.",
        "3.2 700-749: Standard interest rates apply; approval likelihood is high.",
        "3.3 650-699: Approval possible but generally at higher interest rates and with "
        "stricter income/FOIR checks; may require a co-applicant.",
        "3.4 Below 650: Application is typically declined unless strong compensating factors "
        "(e.g., high-value collateral, very low FOIR) are present, subject to credit "
        "committee discretion.",
    ]),

    ("4. Fixed Obligation to Income Ratio (FOIR)",
     "FOIR is calculated as (Total Existing EMIs + Proposed EMI) / Net Monthly Income x 100. "
     "Nova Bank's maximum permissible FOIR is 50% for unsecured loans (personal, auto) and "
     "55% for secured loans (home loans), though this may be relaxed by up to 5 percentage "
     "points for applicants with a CIBIL score above 780."),

    ("5. General Applicability Note",
     "The eligibility criteria, interest rates and fees in this document are illustrative "
     "policy ranges current as of the document's publication and are subject to periodic "
     "revision by Nova Bank. Final terms are confirmed in the individual borrower's sanction "
     "letter and loan agreement, which take precedence over this general policy document."),
]

if __name__ == "__main__":
    build_pdf("personal_loan_policy.pdf", "Personal Loan Policy", personal_loan_sections)
    build_pdf("home_loan_policy.pdf", "Home Loan Policy", home_loan_sections)
    build_pdf("auto_loan_policy.pdf", "Auto Loan Policy", auto_loan_sections)
    build_pdf("emi_and_general_rules.pdf", "EMI Calculation & General Loan Rules", emi_sections)
    print("\nAll synthetic policy documents generated.")

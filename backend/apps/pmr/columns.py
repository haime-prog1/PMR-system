"""The PMR workbook layout, column by column.

This one list drives the upload (reading an existing workbook) and the
Excel export (writing the same layout back out). It holds column positions
and header titles only. No data.

kind:
    text     plain text
    choice   text picked from a dropdown list
    date     date
    money    peso amount
    days     computed number of days
    percent  computed percentage
    computed other computed value
    docdate  a document "number + date" cell, split into <field>_no and <field>_date
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Col:
    letter: str  # column in the "PMR Internal" sheet
    header: str  # header text written on export
    field: str  # Record field or property
    kind: str = "text"
    gppb: bool = False  # also appears in the GPPB-format "PMR" sheet


INTERNAL_COLUMNS = [
    Col("A", "Abstract of Canvass Number", "aoc_number"),
    Col("B", "Evaluation Date", "evaluation_date", "date"),
    Col("C", "End-User/ Implementing", "end_user", "choice"),
    Col("D", "PR Number", "pr_number"),
    Col("E", "Funding Source Internal", "fund_internal", "choice"),
    Col("F", "RFQ No.:", "rfq_number"),
    Col("G", "Technical Working Group", "twg", "choice"),
    Col("H", "Procurement Project", "project", gppb=True),
    Col("I", "PMO/End-User", "pmo_end_user", "choice", gppb=True),
    Col("J", "Is this an Early Procurement Activity?", "early_procurement", "choice", gppb=True),
    Col("K", "Mode of Procurement", "mode", "choice", gppb=True),
    Col("L", "Pre-Proc Conference", "pre_proc", "date", gppb=True),
    Col("M", "Ads/Post of IB", "ib_posting", "date", gppb=True),
    Col("N", "Ave. No. of Days to Commence Procurement\n(Pre-Proc to Posting of IB) (i.3)", "days_preproc_to_ib", "days", gppb=True),
    Col("O", "Pre-bid Conf", "prebid", "date", gppb=True),
    Col("P", "Eligibility Check", "eligibility_check", "date", gppb=True),
    Col("Q", "Sub/Open of Bids", "bid_opening", "date", gppb=True),
    Col("R", "Average No. of Days to open bid proposals\n(Posting of IB to Opening of Bids) (i.4)", "days_ib_to_opening", "days", gppb=True),
    Col("S", "Bid Evaluation", "bid_evaluation", "date", gppb=True),
    Col("T", "Post Qual", "post_qual", "date", gppb=True),
    Col("U", "Date of BAC Resolution Recommending Award", "bac_resolution", "date", gppb=True),
    Col("V", "Accumulated Days in Evaluation of Bids\n(Opening of Bids to Post Qua)", "days_opening_to_postqual", "days", gppb=True),
    Col("W", "Average Number of Days to Recommend Award\n(Opening of Bids to Recommend Award) (i.5)", "days_opening_to_bacreso", "days", gppb=True),
    Col("X", "Average Number of Days to Conclude Procurement\n(IB to BAC Reso) (i.6)", "days_ib_to_bacreso", "days", gppb=True),
    Col("Y", "Notice of Award", "noa", "date", gppb=True),
    Col("Z", "Contract Signing", "contract_signing", "date", gppb=True),
    Col("AA", "Notice to Proceed", "ntp", "date", gppb=True),
    Col("AB", "Average Number of Days to Issue Notice to Proceed\n(NOA to NTP) (i.7)", "days_noa_to_ntp", "days", gppb=True),
    Col("AC", "Average Days from (Posting of IB to NTP) (i.8)", "days_ib_to_ntp", "days", gppb=True),
    Col("AD", "Delivery/ Completion", "delivery", "date", gppb=True),
    Col("AE", "Inspection & Acceptance", "inspection_acceptance", "date", gppb=True),
    Col("AF", "Source of Funds", "source_of_funds", "choice", gppb=True),
    Col("AG", "Total", "abc_total", "computed", gppb=True),
    Col("AH", "MOOE", "abc_mooe", "money", gppb=True),
    Col("AI", "CO", "abc_co", "money", gppb=True),
    Col("AJ", "Total", "contract_total", "computed", gppb=True),
    Col("AK", "MOOE", "contract_mooe", "money", gppb=True),
    Col("AL", "CO", "contract_co", "money", gppb=True),
    Col("AM", "% Variance", "variance", "percent", gppb=True),
    Col("AN", "List of Invited Observers", "observers", gppb=True),
    Col("AO", "Pre-bid Conf", "obs_prebid", "date", gppb=True),
    Col("AP", "Eligibility Check", "obs_eligibility", "date", gppb=True),
    Col("AQ", "Sub/ Open of Bids", "obs_opening", "date", gppb=True),
    Col("AR", "Bid Evaluation", "obs_evaluation", "date", gppb=True),
    Col("AS", "Post Qual", "obs_post_qual", "date", gppb=True),
    Col("AT", "Delivery/\nCompletion/\nAcceptance\n(If applicable)", "obs_delivery", "date", gppb=True),
    Col("AU", "Remarks\n\n(Explaining changes from the APP)", "remarks_display", "choice", gppb=True),
    Col("AV", "Stage", "stage", "computed", gppb=True),
    Col("AW", "Failed", "failed", "computed", gppb=True),
    Col("AX", "A", "supplier_1"),
    Col("AY", "B", "supplier_2"),
    Col("AZ", "C", "supplier_3"),
    Col("BA", "D", "supplier_4"),
    Col("BB", "E", "supplier_5"),
    Col("BC", "F", "supplier_6"),
    Col("BD", "G", "supplier_7"),
    Col("BE", "H", "supplier_8"),
    Col("BF", "TWG RECOMMENDATION", "twg_recommendation"),
    Col("BG", "BAC RECOMMENDATION", "bac_recommendation"),
    Col("BH", "Purchase Order", "purchase_order"),
    Col("BI", "Job Order", "job_order"),
    Col("BJ", "Contract", "contract_no"),
    Col("BK", "Date", "po_jo_contract_date", "date"),
    Col("BL", "ORS/BURS", "ors_burs", "docdate"),
    Col("BM", "DV", "dv", "docdate"),
    Col("BN", "Inspection Report", "inspection_report", "docdate"),
    Col("BO", "ICS/PAR", "ics_par"),
]

# Merged group headers above the column headers: (first, last, title)
INTERNAL_GROUPS = [
    ("L", "AE", "Actual Procurement Activities"),
    ("AG", "AI", "ABC (PhP)"),
    ("AJ", "AL", "Contract Cost (PhP)"),
    ("AO", "AT", "Date of Receipt of Invitation"),
    ("AX", "BE", "Suppliers"),
]

# The GPPB "PMR" sheet: PAP code first, then the gppb columns in order.
GPPB_COLUMNS = [Col("A", "Code\n(PAP)", "pap_code")] + [c for c in INTERNAL_COLUMNS if c.gppb]

# Columns the upload checks to confirm it is reading the right layout.
ANCHORS = {"D": "pr number", "H": "procurement project", "K": "mode of procurement", "AF": "source of funds"}

# Columns whose dropdown lists are read from the workbook's data validation.
DROPDOWN_COLUMNS = {
    "C": "END_USER",
    "E": "FUND_INTERNAL",
    "G": "TWG",
    "I": "PMO",
    "K": "MODE",
    "AF": "SOURCE_OF_FUNDS",
    "AU": "REMARKS",
}

# Milestones in order, with the stage name used in the Stage column.
MILESTONES = [
    ("pre_proc", "Pre-Proc"),
    ("ib_posting", "Posting of IB"),
    ("prebid", "Pre-Bid"),
    ("eligibility_check", "Eligibility Check"),
    ("bid_opening", "Opening of Bids"),
    ("bid_evaluation", "Bid Evaluation"),
    ("post_qual", "Post Qualification"),
    ("bac_resolution", "BAC Reso"),
    ("noa", "NOA"),
    ("contract_signing", "Contract Signing"),
    ("ntp", "NTP"),
    ("delivery", "Delivery"),
    ("inspection_acceptance", "Inspection & Acceptance"),
]

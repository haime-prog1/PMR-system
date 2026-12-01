# Digital PMR: Implementation Plan

**Project:** Digital Procurement Monitoring Report (PMR) system for the Procurement Section
**Status:** Draft for review

> **Data policy:** This repository holds code and documentation only. No procurement records, names, supplier details, amounts, document numbers or list values from the agency's PMR workbook are stored here. Reference lists and records are loaded into the running system's database at deployment time, from files kept outside the repository (see §6.2 and §12).

---

## 1. Current process (spreadsheet-based PMR)

### 1.1 Structure

The PMR is maintained as a multi-tab spreadsheet:

| Tab | Purpose |
|---|---|
| Internal register | The working register, with one row per PR/RFQ. Completed and ongoing activities are separated by manual section rows. |
| GPPB-format PMR | The official PMR layout, filled separately from the internal register. |
| Indicators ("Tool 1") | GPPB indicators 1–9: processed vs APP, variance, timeliness by mode, EPA, failure stages, ageing. |
| Validation lists | Dropdown sources: remarks, status, stage, source of funds. |
| Employee list | End-user names for the dropdown. |
| Mode reference | Legal text on modes of procurement. |

**Column groups in the internal register:**

1. **Identification:** abstract of canvass no., evaluation date, end-user, PR no., internal fund source, RFQ no., TWG category, project title, PMO/unit, early procurement flag, mode of procurement
2. **Milestones:** pre-procurement conference through inspection and acceptance, with computed "days between" columns (GPPB timeliness indicators)
3. **Financials:** source of funds, ABC (total/MOOE/CO), contract cost (total/MOOE/CO), % variance
4. **Observers:** dates invitations were received for each stage
5. **Status:** remarks, derived stage, derived failed flag
6. **Suppliers:** several bidders per row, each stored as free text (name, bid amount and compliance together)
7. **Post-award documents:** TWG/BAC recommendation, PO, JO, contract, ORS/BURS, DV, inspection report, ICS/PAR

### 1.2 Dropdown lists to carry over as managed lists

PMO/unit, internal fund source, source of funds (GPPB), TWG category, mode of procurement, early procurement (Yes/No), remarks, and end-user (employee list). The system stores these as admin-editable reference tables. Their values are imported at deployment and are not kept in this repository.

### 1.3 Problems with the spreadsheet approach

| # | Issue | Effect |
|---|---|---|
| P1 | Milestone dates are often left blank. | Timeliness and ageing indicators can't be computed. |
| P2 | Contract cost and its MOOE/CO split are often incomplete. | Variance and Indicator 2 are blank or wrong. |
| P3 | Remarks/status are often left blank. | Status-based indicators have nothing to count. |
| P4 | Supplier bids are stored as free text across many columns. | Bids can't be compared, the lowest compliant bid can't be found, and there is no supplier history. |
| P5 | Some cells mix document numbers and dates, and some date cells are invalid. | Dates can't be sorted, filtered or reported. |
| P6 | Values are sometimes typed into the wrong column. | Totals are wrong. |
| P7 | Indicator formulas use hard-coded ranges and contain broken references. | Indicators stop working as rows are added. |
| P8 | The GPPB-format PMR is a second, hand-filled copy. | Data is entered twice and the two copies drift apart. |
| P9 | Completed and ongoing activities are separated by row position. | A record has to be moved by hand when its status changes. |
| P10 | The mode list follows RA 9184 labels, while the reference tab cites RA 12009 (NGPA) IRR. | Needs a policy decision (see §9). |
| P11 | Supporting documents are not linked to records. | Audit (COA) and document retrieval are slow. |

---

## 2. Goals

1. **Single source of truth.** One record per procurement project. The internal register, the GPPB PMR and the indicators are all *generated* from it.
2. **Dropdowns everywhere a value is not free text.** All lists are maintainable by an admin.
3. **Automation.** Numbering, stage/status, day counts, variance, lowest compliant bid, and the completed/ongoing split are computed, never typed.
4. **File attachments per stage**, with a required-documents checklist driven by the mode of procurement.
5. **Upload/import** of existing data and future bulk data.
6. **One-click reports** in GPPB format (Excel/PDF), plus internal dashboards.
7. **Audit trail:** who changed what and when.

---

## 3. Recommended solution

### 3.1 Approach: a web application, hosted by the agency

| Option | Pros | Cons |
|---|---|---|
| **A. Web app (recommended)**: Django + PostgreSQL | Relational data (suppliers, bids, documents); exact-format Excel export; role-based access; audit log; scales over years. | Needs a server and a maintainer. |
| B. Google Workspace (AppSheet or Apps Script over Sheets + Drive) | Fast to start; no server. | Still a spreadsheet underneath; weak audit log; complex GPPB export is awkward; licensing. |

**Why Django:** the built-in admin covers list maintenance. Auth, permissions and uploads come out of the box. `openpyxl` reproduces the GPPB template cell-for-cell. The stack is easy for a small in-house IT team to maintain.

### 3.2 Stack

- **Backend:** Python 3.12, Django 5, Django REST Framework
- **DB:** PostgreSQL 16
- **Frontend:** Django templates + HTMX + Alpine.js; Tom Select for searchable dropdowns
- **Files:** Private storage (local/NAS or S3-compatible such as MinIO) via `django-storages`. Downloads go through a permission check.
- **Reports:** `openpyxl` (Excel), WeasyPrint (PDF), Chart.js (dashboard)
- **Background jobs:** Django-Q or Celery + Redis, for imports, exports and reminders
- **Deployment:** Docker Compose (app, db, redis, nginx), nightly DB and file backups
- **Security / compliance:** HTTPS, role-based access, audit log (`django-simple-history`), Data Privacy Act (RA 10173) controls

---

## 4. Data model

```
ProcurementProject ─┬─ Milestone (dated stages)
                    ├─ Bid (N) ── Supplier
                    ├─ Award (0..1) ── Supplier
                    ├─ PostAwardDocument (N): PO / JO / Contract / ORS-BURS / DV / IAR / ICS-PAR
                    ├─ ObserverInvitation (N)
                    ├─ Attachment (N) ── DocumentType
                    └─ HistoryRecord (audit, N)
```

### 4.1 Core tables

**ProcurementProject:** pr_number, rfq_number, aoc_number, pap_code (FK), title, end_user (FK Employee), pmo_unit (FK Unit, auto-filled from end-user), twg_category (FK), fund_internal (FK), source_of_funds (FK), mode (FK; drives which milestones and documents apply), is_early_procurement, abc_mooe, abc_co, abc_total (computed), app_reference, evaluation_date, remarks (FK + free text), stage and status (computed), audit fields.

**Milestone:** pre_proc, ib_posting, prebid, eligibility_check, bid_opening, bid_evaluation, post_qual, bac_resolution, noa, contract_signing, ntp, delivery, inspection_acceptance. "Not applicable" comes from the mode, not from typing N/A.

**Supplier:** name (unique, normalised), address, TIN, PhilGEPS reg. no., contact, blacklist flag.

**Bid:** project, supplier, bid_amount, is_compliant, non-compliance reason, rank (computed).

**Award:** project, supplier, contract_mooe, contract_co, contract_total (computed), TWG recommendation, BAC recommendation.

**PostAwardDocument:** project, doc_type, number, date (stored in separate fields), accountable person, attachment.

**Attachment:** project, document_type, file, version, uploaded_by, uploaded_at, sha256, notes.

### 4.2 Reference lists (admin-maintained)
Unit, Employee, ProcurementMode (legal basis, `requires_bidding_stages`, `requires_rfq`, required-docs set), TWGCategory, FundSource, RemarkOption (`implies_status`), DocumentType, PAP code, Stage.

---

## 5. Automation rules

| # | Rule |
|---|---|
| A1 | **Auto-numbering** for PR, RFQ and AOC. The format is configurable in the admin to match the agency's convention. Numbers are gap-free and generated in a transaction. |
| A2 | **Mode-driven form:** only the milestones and documents that apply to the selected mode are shown; the rest are marked N/A automatically. |
| A3 | **Day intervals** for GPPB indicators i.3–i.8 are computed on save. |
| A4 | **Date sequence validation:** each milestone must be on or after the previous one, with a warning for weekends and holidays. |
| A5 | **Stage and status are derived** from milestones and remarks. |
| A6 | **Completed and ongoing lists are filtered views**, not row positions. |
| A7 | **ABC and contract totals, % variance and savings** are computed. |
| A8 | **Bid ranking:** the lowest compliant bid is proposed for award (BAC can override with a reason), and contract amount must not exceed ABC. |
| A9 | **Selecting the end-user fills in the PMO unit.** |
| A10 | **Ageing flags:** activities are bucketed 0–44 / 45–90 / 91–180 / >180 days, with alerts. |
| A11 | **Missing-document alerts**, e.g. a project marked completed without an IAR or DV attached. |
| A12 | **Duplicate and split-contract warnings.** |

---

## 6. File attachments and uploading

### 6.1 Per-record attachments
- Drag-and-drop upload on each record and each milestone.
- Required-documents checklist per mode (configurable), shown as ✅/⬜ per document.
- Allowed types are PDF, images, DOCX and XLSX. Size limit is configurable. Files are hashed to detect duplicates.
- Files are renamed automatically on upload: `{PR No}_{DocType}_{YYYYMMDD}_v{n}.ext`.
- Versioning and soft delete, both audited. Inline preview for PDF and images.

### 6.2 Bulk upload / import
- **Migration importer:** reads the existing PMR workbook *at runtime*, uploaded through the admin UI or passed as a path to a management command.
  - Splits free-text supplier cells into Supplier and Bid records.
  - Splits combined number + date cells into separate fields.
  - De-duplicates names.
  - Produces an exceptions report, viewable only inside the system.
  - The workbook itself is never committed.
- **Template import** (Excel/CSV) with a preview, row-level validation and a commit step.
- **Bulk attachment upload:** a ZIP of files named by PR number is matched to records automatically.

---

## 7. Report generation

| Report | Format | Content |
|---|---|---|
| GPPB PMR | Excel (GPPB template) + PDF | Completed and ongoing sections, milestones, financials, totals, "as of" date, signatories |
| Internal register | Excel / grid | Full view with filters |
| Indicators 1–9 | Dashboard + Excel | Processed vs APP, variance, timeliness by mode, amount and volume by mode, ageing, status distribution, EPA, failure stages |
| Status per unit | PDF/Excel | Pending items per PMO |
| Supplier history | Screen/Excel | Bids, awards, compliance |
| Document compliance | Screen/Excel | Records missing required attachments |
| Ageing / overdue | Dashboard + email | Ongoing activities by age bucket |

All reports accept filters (as-of date, unit, mode, fund, status). Every export is logged.

---

## 8. Users and roles

| Role | Can do |
|---|---|
| Admin | Manage lists, users and the required-documents matrix |
| Procurement Staff / BAC Secretariat | Create and edit records, bids, awards and attachments; generate reports |
| BAC / TWG member | View; record recommendations; attach evaluation documents |
| End-User (PMO) | View own unit's PRs (read-only); optionally submit PRs |
| Supply / Property | Record IAR and ICS/PAR; attach delivery documents |
| Budget / Accounting | Record ORS/BURS and DV |
| Management / Viewer | Dashboards and reports only |

---

## 9. Decisions

### Decided
1. **Mode labels: keep both RA 9184 and RA 12009 (NGPA).**
   - Each mode stores its legal basis. The same name can exist under both laws.
   - Each NGPA mode can be linked to its RA 9184 counterpart (`equivalent`), so indicators can be shown per law or combined.
   - Retired modes are set inactive; they stay on old records but leave the dropdowns.
2. **Hosting: on-prem.**
   - Docker Compose (PostgreSQL, Django/gunicorn, nginx with TLS, nightly backup) on an agency server.
   - Uploaded files are stored on the server and downloaded only through permission-checked views.
   - See `docs/deployment.md`.
3. **Login: Google.**
   - Google Workspace sign-in, restricted to the agency domain. The e-mail domain, Google's hosted-domain claim and verified status are all checked.
   - New users land on "Awaiting access" until an Admin assigns a role.
   - One local superuser is kept for break-glass access to `/admin/`.
   - The server needs outbound HTTPS to Google and a DNS name, which may be internal-only.

### Still open
4. **GPPB template:** which PMR template version must the export match?
5. **PR intake:** do end-users submit PRs in the system, or does Procurement encode everything?
6. **APP data:** is the APP available in a structured file? Indicator 1 needs it.
7. **Signatories** for the generated PMR.

---

## 10. Phased roadmap

| Phase | Scope | Est. |
|---|---|---|
| 0. Setup | Repo, Docker, CI, auth, roles, reference-list import | 1 wk |
| 1. Core register | Project CRUD, dropdowns, numbering, mode-driven milestones, computed fields, views, audit | 3 wks |
| 2. Bids and awards | Supplier master, bid grid, ranking, award, variance, post-award documents | 2 wks |
| 3. Attachments | Upload/preview/versioning, required-docs checklist, bulk ZIP upload | 2 wks |
| 4. Migration | Workbook importer, exceptions report, staff clean-up | 1–2 wks |
| 5. Reports | GPPB PMR export, internal export, indicators, dashboard | 2–3 wks |
| 6. Alerts and polish | Alerts, unit/supplier reports, UAT, training, go-live | 2 wks |

**MVP (Phases 0–2 + 4 + the GPPB export): about 8 weeks.**

### Acceptance criteria
- All existing records imported, with the exceptions report resolved
- The GPPB PMR export matches a manually checked sample
- Indicators reconcile with a hand calculation for one period
- Required-documents checklist shown for completed records
- UAT passed for each role

---

## 11. Proposed repository layout

```
pmr-system/
├── docker-compose.yml
├── backend/
│   ├── config/
│   ├── apps/
│   │   ├── core/          # units, employees, reference lists, auth/roles
│   │   ├── procurement/   # projects, milestones, rules
│   │   ├── suppliers/     # suppliers, bids, awards
│   │   ├── documents/     # attachments, required-docs matrix
│   │   ├── reports/       # GPPB PMR, indicators, dashboards
│   │   └── imports/       # workbook migration, template import
│   ├── templates/
│   └── tests/             # synthetic fixtures only, never real records
└── docs/
    └── PLAN.md
```

---

## 12. Data handling rules for this repository

- No real procurement data in the repo: no workbooks, CSV exports, database dumps, uploaded attachments or screenshots containing records.
- Tests and demo seeds use **synthetic** data only.
- `.gitignore` blocks spreadsheet, CSV, dump and media files by default.
- Reference-list values (units, employees, modes, etc.) are loaded into the database at deployment from files kept outside the repository, or entered through the admin UI.
- Secrets (DB passwords, keys) go in environment variables, never in the repo.

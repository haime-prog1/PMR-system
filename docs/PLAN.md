# Digital PMR: Plan

**Goal:** digitalize the existing PMR workbook as it is. It keeps the same columns, dropdowns and report layout, and adds file attachments, upload and Excel export. Nothing more.

> **Data policy:** this repository holds code only. No records, names, list values or workbooks from the PMR are stored here. Data lives in the system's database on the agency server.

## What it does

| Workbook | Digital PMR |
|---|---|
| One row per procurement in "PMR Internal" | One **record** per row, with the same columns in the same groups |
| Dropdown cells (end-user, unit, fund, TWG, mode, source of funds, remarks) | The same dropdowns, editable under **Dropdown options**. Both RA 9184 and RA 12009 modes can be in the Mode list. |
| Formula columns (days between stages, ABC/contract totals, % variance, stage, failed) | Calculated automatically |
| Completed / Ongoing sections | A **Section** field on each record, plus a filter |
| Supporting documents kept elsewhere | **Attachments** on each record (PDF, images, Word, Excel; 25 MB each) |
| Separate "PMR" tab (GPPB format) | **Export PMR (Excel)** creates both "PMR Internal" and "PMR" sheets in the workbook layout, with section totals and an "as of" date |
| — | **Upload workbook** brings in an existing .xlsx: all rows plus the dropdown lists |

## Screens

- **PMR records:** list with search and filters (section, unit, mode, TWG, fund, remarks); buttons for Upload workbook, Export PMR (Excel) and Add.
- **Record form:** grouped like the workbook (Procurement, Actual procurement activities, ABC and contract cost, Observers, Remarks, Suppliers, Recommendation and documents, Attachments).
- **Dropdown options:** add, rename or reorder list values.

## Users

- Google sign-in, limited to the agency's Google Workspace domain.
- Two groups: **Editor** (add, edit, upload, export) and **Viewer** (view and export).
- New users wait until an admin adds them to a group.

## Hosting

- On-prem: Docker Compose with PostgreSQL, the app and nginx (HTTPS). See `docs/deployment.md`.

## Upload notes

- The upload reads the "PMR Internal" layout: header row with "PR Number" in D, "Procurement Project" in H, and so on.
- Every row becomes a record. Rows that share a PR number are kept separately.
- Uploading the same file twice adds nothing.
- Cells that can't be read as dates or amounts are left blank and listed after the upload, so staff can fix them in the form.
- Cells holding a number and a date (ORS/BURS, DV, Inspection Report) are split into a number field and a date field.
- After the first upload, keep the PMR up to date in the system rather than in the spreadsheet.

## Possible later additions (only if wanted)

- Tool 1 indicators page
- Reminders for long-running ongoing procurements

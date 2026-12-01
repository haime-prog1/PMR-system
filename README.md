# Digital PMR

The Procurement Monitoring Report workbook as **one standalone HTML file**: `pmr.html`.
There is no server, no installation and no internet needed. Open the file in Chrome, Edge or Firefox.

## What it does

- **Records:** one record per workbook row, with the same columns and groups. Search and filter by section, PMO/End-User, mode and remarks.
- **Dropdowns:** the same lists as the workbook. Edit them under **Dropdown lists**, or with the **+** button next to a dropdown. Both RA 9184 and RA 12009 modes can be listed.
- **Calculated columns:** days between stages (i.3–i.8), ABC and contract totals, % variance, stage and failed.
- **Attachments:** add files to each record (PR, RFQ, Abstract, NOA, PO, IAR, DV and so on). Click a file to open it.
- **Upload workbook:** reads the PMR workbook (.xlsx, "PMR Internal" sheet) and brings in all rows plus the dropdown lists. Uploading the same file again adds nothing.
- **Export PMR (Excel):** creates an .xlsx with the **PMR Internal** and GPPB **PMR** sheets in the workbook layout, with Completed/Ongoing totals and an "as of" date. Export all records, or only the ones currently filtered.
- **Backup / Restore:** saves everything (records, attachments, lists) to one .json file, and restores it on any computer.

## Important: where the data is kept

Data is saved **inside the browser** on the computer where the file is opened. It is not saved in the HTML file.

- Use the same computer and browser every time.
- Clearing browser data ("cookies and site data") deletes the PMR. **Download a backup regularly** and keep it on a shared drive.
- To work on another computer, restore the latest backup there.
- Only one person should update the PMR at a time. Pass the latest backup along when someone else takes over.

## Data policy

This repository contains the HTML file only. Never commit workbooks, backups or exported files. `.gitignore` blocks `.xlsx`, `.csv` and backup files.

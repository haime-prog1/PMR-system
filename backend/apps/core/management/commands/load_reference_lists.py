"""Load dropdown reference lists from a JSON file kept OUTSIDE the repository.

Usage:
    python manage.py load_reference_lists /secure/path/reference_lists.json [--dry-run]

The file format is documented in docs/reference-lists-format.md and
illustrated, with synthetic values only, by fixtures/sample_reference_lists.json.
Entries are upserted by their natural key, so the command can be re-run after
the file is edited. Entries missing from the file are left untouched.
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.core.models import (
    DocumentType,
    Employee,
    FundSource,
    InternalFund,
    LegalBasis,
    PAPCode,
    ProcurementMode,
    ProcurementStatus,
    RemarkOption,
    Stage,
    TWGCategory,
    Unit,
)

LABEL_LISTS = {
    "twg_categories": TWGCategory,
    "internal_funds": InternalFund,
    "fund_sources": FundSource,
    "stages": Stage,
}


class DryRun(Exception):
    pass


class Command(BaseCommand):
    help = "Upsert reference lists (units, employees, modes, ...) from an external JSON file."

    def add_arguments(self, parser):
        parser.add_argument("path", help="Path to the reference-lists JSON file (outside the repo).")
        parser.add_argument("--dry-run", action="store_true", help="Validate and report without saving.")

    def handle(self, *args, path, dry_run, **options):
        file = Path(path)
        if not file.is_file():
            raise CommandError(f"File not found: {file}")
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise CommandError(f"Invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise CommandError("Top level of the file must be an object.")

        self.counts = {}
        try:
            with transaction.atomic():
                self._load(data)
                if dry_run:
                    raise DryRun
        except DryRun:
            self.stdout.write(self.style.WARNING("Dry run: nothing saved."))
        for key, (created, updated) in self.counts.items():
            self.stdout.write(f"{key}: {created} created, {updated} updated")
        if not dry_run:
            self.stdout.write(self.style.SUCCESS("Reference lists loaded."))

    # -- helpers ---------------------------------------------------------
    def _tally(self, key, created):
        c, u = self.counts.get(key, (0, 0))
        self.counts[key] = (c + 1, u) if created else (c, u + 1)

    def _rows(self, data, key):
        rows = data.get(key, [])
        if not isinstance(rows, list):
            raise CommandError(f"'{key}' must be a list.")
        return rows

    def _require(self, row, key, field):
        value = row.get(field)
        if value in (None, ""):
            raise CommandError(f"'{key}' entry is missing '{field}': {row!r}")
        return value

    def _common(self, row, index):
        return {
            "is_active": bool(row.get("is_active", True)),
            "sort_order": int(row.get("sort_order", index)),
        }

    def _load(self, data):
        for index, row in enumerate(self._rows(data, "units")):
            code = self._require(row, "units", "code")
            _, created = Unit.objects.update_or_create(
                code=code, defaults={"name": row.get("name", ""), **self._common(row, index)}
            )
            self._tally("units", created)

        for key, model in LABEL_LISTS.items():
            for index, row in enumerate(self._rows(data, key)):
                label = self._require(row, key, "label")
                _, created = model.objects.update_or_create(label=label, defaults=self._common(row, index))
                self._tally(key, created)

        for index, row in enumerate(self._rows(data, "pap_codes")):
            code = self._require(row, "pap_codes", "code")
            _, created = PAPCode.objects.update_or_create(
                code=code, defaults={"description": row.get("description", ""), **self._common(row, index)}
            )
            self._tally("pap_codes", created)

        statuses = set(ProcurementStatus.values)
        for index, row in enumerate(self._rows(data, "remark_options")):
            label = self._require(row, "remark_options", "label")
            status = row.get("implies_status", "")
            if status and status not in statuses:
                raise CommandError(f"Unknown implies_status '{status}'. Use one of {sorted(statuses)}.")
            _, created = RemarkOption.objects.update_or_create(
                label=label,
                defaults={
                    "implies_status": status,
                    "allows_free_text": bool(row.get("allows_free_text", False)),
                    **self._common(row, index),
                },
            )
            self._tally("remark_options", created)

        bases = set(LegalBasis.values)
        modes_by_key = {}
        mode_rows = self._rows(data, "procurement_modes")
        for index, row in enumerate(mode_rows):
            name = self._require(row, "procurement_modes", "name")
            basis = self._require(row, "procurement_modes", "legal_basis")
            if basis not in bases:
                raise CommandError(f"Unknown legal_basis '{basis}'. Use one of {sorted(bases)}.")
            mode, created = ProcurementMode.objects.update_or_create(
                name=name,
                legal_basis=basis,
                defaults={
                    "section": row.get("section", ""),
                    "requires_bidding_stages": bool(row.get("requires_bidding_stages", False)),
                    "requires_rfq": bool(row.get("requires_rfq", False)),
                    "is_alternative": bool(row.get("is_alternative", True)),
                    **self._common(row, index),
                },
            )
            modes_by_key[(name, basis)] = mode
            self._tally("procurement_modes", created)
        # Second pass: link equivalents across RA 9184 / RA 12009.
        for row in mode_rows:
            eq = row.get("equivalent")
            if not eq:
                continue
            mode = modes_by_key[(row["name"], row["legal_basis"])]
            try:
                mode.equivalent = ProcurementMode.objects.get(name=eq["name"], legal_basis=eq["legal_basis"])
            except (KeyError, TypeError) as exc:
                raise CommandError(f"'equivalent' must have 'name' and 'legal_basis': {eq!r}") from exc
            except ProcurementMode.DoesNotExist as exc:
                raise CommandError(f"Equivalent mode not found: {eq!r}") from exc
            mode.save(update_fields=["equivalent"])

        for index, row in enumerate(self._rows(data, "document_types")):
            code = self._require(row, "document_types", "code")
            doc, created = DocumentType.objects.update_or_create(
                code=code, defaults={"name": row.get("name", code), **self._common(row, index)}
            )
            if "required_for_modes" in row:
                required = []
                for ref in row["required_for_modes"]:
                    try:
                        required.append(ProcurementMode.objects.get(name=ref["name"], legal_basis=ref["legal_basis"]))
                    except ProcurementMode.DoesNotExist as exc:
                        raise CommandError(f"Mode not found for document type {code}: {ref!r}") from exc
                doc.required_for_modes.set(required)
            self._tally("document_types", created)

        for index, row in enumerate(self._rows(data, "employees")):
            full_name = " ".join(str(self._require(row, "employees", "full_name")).split())
            unit = None
            if row.get("unit"):
                try:
                    unit = Unit.objects.get(code=row["unit"])
                except Unit.DoesNotExist as exc:
                    raise CommandError(f"Unknown unit '{row['unit']}' for employee {full_name}") from exc
            _, created = Employee.objects.update_or_create(
                full_name=full_name,
                unit=unit,
                defaults={"email": row.get("email", ""), **self._common(row, index)},
            )
            self._tally("employees", created)

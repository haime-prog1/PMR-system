# Reference lists file format

The dropdown lists (units, employees, modes, etc.) are loaded from a JSON file
that is kept **outside this repository**, for example on the server under
`/srv/pmr-private/`. Load or update them with:

```bash
docker compose exec web python manage.py load_reference_lists /path/to/reference_lists.json --dry-run
docker compose exec web python manage.py load_reference_lists /path/to/reference_lists.json
```

- Entries are matched by their key (shown below) and updated in place. The command can be re-run whenever the file changes.
- Entries missing from the file are **not** deleted. To retire a value, set `"is_active": false`. It disappears from dropdowns but stays on old records.
- The whole load runs in one transaction, so if any entry is invalid nothing is saved.
- Every entry accepts optional `is_active` (default `true`) and `sort_order` (default: position in the list).
- Lists can also be maintained by hand in the admin site (`/admin/`).

`backend/fixtures/sample_reference_lists.json` shows the format with **synthetic** values only.

| Key | Matched by | Fields |
|---|---|---|
| `units` | `code` | `code`*, `name` |
| `employees` | `full_name` + `unit` | `full_name`*, `unit` (a unit `code`), `email` |
| `procurement_modes` | `name` + `legal_basis` | `name`*, `legal_basis`* (`RA9184` or `RA12009`), `section`, `requires_bidding_stages`, `requires_rfq`, `is_alternative`, `equivalent` (`{"name", "legal_basis"}` of the counterpart mode) |
| `twg_categories` | `label` | `label`* |
| `internal_funds` | `label` | `label`* |
| `fund_sources` | `label` | `label`* |
| `pap_codes` | `code` | `code`*, `description` |
| `remark_options` | `label` | `label`*, `implies_status` (`ONGOING`, `AWARDED`, `COMPLETED`, `FAILED`, `CANCELLED`), `allows_free_text` |
| `stages` | `label` | `label`* |
| `document_types` | `code` | `code`*, `name`, `required_for_modes` (list of `{"name", "legal_basis"}`) |

\* required

## Both RA 9184 and RA 12009 modes

The same mode name can exist once per legal basis. Link each new NGPA mode to its RA 9184 counterpart with `equivalent`. Reports can then show each mode under its own label and also roll the two together.

# PMR-system

Digital Procurement Monitoring Report (PMR) for the Procurement Section.

- **Plan:** [docs/PLAN.md](docs/PLAN.md)
- **Deployment (on-prem, Google login):** [docs/deployment.md](docs/deployment.md)
- **Reference lists file format:** [docs/reference-lists-format.md](docs/reference-lists-format.md)

> This repository contains code and documentation only. Real procurement data, list values, workbooks and uploaded files must never be committed (see `.gitignore` and PLAN §12).

## Local development

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
export DJANGO_DEBUG=1            # uses SQLite locally; set POSTGRES_* to use PostgreSQL
python manage.py migrate
python manage.py setup_roles
python manage.py load_reference_lists fixtures/sample_reference_lists.json   # synthetic data
python manage.py createsuperuser
python manage.py runserver
```

Google login needs `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `GOOGLE_ALLOWED_DOMAINS`. Without them, use `/admin/` with the superuser.

## Tests

```bash
cd backend && DJANGO_DEBUG=1 python manage.py test
```

## Status

- [x] Phase 0: project setup, Google login (domain-restricted), roles, reference lists (RA 9184 + RA 12009 modes), audit history, on-prem Docker deployment, CI
- [ ] Phase 1: core procurement register
- [ ] Phase 2: bids and awards
- [ ] Phase 3: attachments
- [ ] Phase 4: migration of existing workbook
- [ ] Phase 5: reports
- [ ] Phase 6: alerts and go-live

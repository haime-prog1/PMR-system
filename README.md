# PMR-system

The Procurement Monitoring Report workbook, digitalized: the same columns and dropdowns, file attachments, workbook upload, and Excel export in the PMR layout.

- What it does: [docs/PLAN.md](docs/PLAN.md)
- Installing on the server: [docs/deployment.md](docs/deployment.md)

> Code only. No PMR data, workbooks or uploaded files are stored in this repository.

## Run locally

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Sign in at http://127.0.0.1:8000/admin/local-login/ and use **Upload workbook** to load a PMR file.

## Tests

```bash
cd backend && DJANGO_DEBUG=1 python manage.py test
```

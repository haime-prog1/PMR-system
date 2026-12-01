# On-prem deployment

## 1. Server requirements

- Linux server (Ubuntu 22.04/24.04 LTS recommended), 2 vCPU, 4 GB RAM, 100 GB+ disk (attachments grow over time)
- Docker Engine with the Compose plugin
- A DNS name for the system, e.g. `pmr.<agency-domain>`. It may resolve only on the internal network.
- **Outbound HTTPS from the server to Google** (`accounts.google.com`, `oauth2.googleapis.com`, `openidconnect.googleapis.com`, `www.googleapis.com`) for Google login
- A TLS certificate for the DNS name (agency CA or a public CA). Put `fullchain.pem` and `privkey.pem` in `deploy/certs/`, or point `TLS_CERT_DIR` at their folder.

## 2. Google login setup (one time, done by the Workspace admin)

1. Open Google Cloud Console and create (or pick) a project owned by the agency's Workspace.
2. Go to **APIs & Services → OAuth consent screen** and choose **User type: Internal**. Only accounts in your Workspace can then use it.
3. Go to **APIs & Services → Credentials → Create credentials → OAuth client ID** and choose **Web application**.
   - Authorized JavaScript origin: `https://pmr.<agency-domain>`
   - Authorized redirect URI: `https://pmr.<agency-domain>/accounts/google/login/callback/`
4. Copy the client ID and secret into `.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`), and set `GOOGLE_ALLOWED_DOMAINS` to the Workspace domain.

Google requires the redirect URI to use a real domain name, not an IP address. The name only has to resolve for users' browsers, so an internal-only DNS record works.

The system checks the domain itself as well. Only verified accounts whose e-mail domain *and* Google hosted-domain claim match `GOOGLE_ALLOWED_DOMAINS` can sign in. If that variable is empty, nobody can sign in.

## 3. First start

```bash
cp .env.example .env          # then edit every value
docker compose up -d --build
docker compose exec web python manage.py createsuperuser   # break-glass admin (local password, /admin/ only)
docker compose exec web python manage.py load_reference_lists /path/outside/repo/reference_lists.json
```

`migrate` and `setup_roles` run automatically each time the web container starts.

## 4. Giving people access

1. The person signs in once with Google and lands on "Awaiting access".
2. An Admin opens `/admin/` → **Users**, picks the user and adds a role group (Admin, Procurement Staff, BAC / TWG, End-User, Supply / Property, Budget / Accounting, Management / Viewer).
3. Admins who should use the admin site also need **Staff status** ticked.

## 5. Backups

- The `backup` service writes a database dump and a media archive to `BACKUP_DIR` every 24 hours.
- It keeps `BACKUP_KEEP_DAYS` days of backups and prunes older ones.
- Copy `BACKUP_DIR` to separate storage (NAS or tape) as part of the agency's routine.

Restore:

```bash
docker compose exec -T db pg_restore --clean -U "$POSTGRES_USER" -d "$POSTGRES_DB" < backups/db-YYYYMMDD-HHMMSS.dump
docker compose run --rm -v "$PWD/backups:/backups" web tar -xzf /backups/media-YYYYMMDD-HHMMSS.tar.gz -C /app/media
```

Test a restore on a spare machine at least once before go-live.

## 6. Updating

```bash
git pull
docker compose up -d --build
```

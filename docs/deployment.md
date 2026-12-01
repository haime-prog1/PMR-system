# On-prem deployment

## 1. Server

- Linux server with Docker Engine and the Compose plugin (2 vCPU, 4 GB RAM, 100 GB+ disk for attachments)
- A DNS name for the system, e.g. `pmr.<agency-domain>`. It may resolve only on the internal network.
- Outbound HTTPS from the server to Google, for sign-in
- A TLS certificate for that name: put `fullchain.pem` and `privkey.pem` in `deploy/certs/`

## 2. Google sign-in (one time, done by the Workspace admin)

1. Open Google Cloud Console → **APIs & Services → OAuth consent screen** and choose **User type: Internal**.
2. Go to **Credentials → Create credentials → OAuth client ID** and choose **Web application**.
   - Authorized JavaScript origin: `https://pmr.<agency-domain>`
   - Authorized redirect URI: `https://pmr.<agency-domain>/accounts/google/login/callback/`
3. Put the client ID and secret in `.env`, and set `GOOGLE_ALLOWED_DOMAINS` to the Workspace domain.

## 3. Start

```bash
cp .env.example .env        # fill in every value
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

The superuser signs in with a password at `/admin/local-login/`. Everyone else uses **Sign in with Google**.

## 4. First use

1. Sign in as the superuser and open **PMR records → Upload workbook**.
2. Upload the PMR workbook (.xlsx). Records and dropdown lists are loaded.
3. Staff sign in with Google once. The superuser then opens **Users**, picks each person and adds them to the **Editor** or **Viewer** group.

## 5. Backup

Back up the database and the attachments regularly, for example with a nightly cron job on the server:

```bash
docker compose exec -T db pg_dump -U pmr -Fc pmr > /backup/pmr-$(date +%F).dump
docker run --rm -v pmr-system_media:/media -v /backup:/backup alpine tar -czf /backup/media-$(date +%F).tar.gz -C /media .
```

## 6. Update

```bash
git pull && docker compose up -d --build
```

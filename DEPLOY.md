# Deploying the cloud (public) side

This is for the **cloud VPS only** — a read-only mirror of the site server, reachable over the
internet, kept up to date by the sync job running back at the crusher site. The site mini-PC itself
doesn't change: it keeps running locally as before.

## 1. Get a VPS and a domain

- VPS: Hetzner CX22 (~€4/mo) or a DigitalOcean $6/mo droplet. Either is plenty — Ubuntu 24.04 image.
- Domain: any registrar (Porkbun, Namecheap). Point an A record at the VPS's IP
  (`brio.yourdomain.com -> <vps ip>`), give DNS a few minutes to propagate.

## 2. Basic server setup

```bash
ssh root@<vps ip>
adduser brio --disabled-password
apt update && apt install -y postgresql caddy python3-venv git ufw

# Firewall: only SSH, HTTP, HTTPS reach this box from the internet. Postgres (5432) is NOT opened —
# it only needs to accept connections from localhost (the backend running on the same machine).
ufw allow OpenSSH
ufw allow 80
ufw allow 443
ufw enable
```

## 3. Postgres — a dedicated user and database, not the defaults

```bash
sudo -u postgres psql
CREATE ROLE brio WITH LOGIN PASSWORD '<a long random password, NOT "brio">';
CREATE DATABASE brio_cloud OWNER brio;
\q
```
Confirm Postgres is listening on `localhost` only (`listen_addresses = 'localhost'` in
`postgresql.conf`, the Ubuntu default) — never `0.0.0.0`.

## 4. Deploy the backend

```bash
su - brio
git clone <your repo url> /opt/brio   # or scp the folder up
cd /opt/brio/backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Edit `/opt/brio/backend/.env`:
- `DATABASE_URL=postgresql://brio:<that password>@localhost:5432/brio_cloud`
- `JWT_SECRET=` — generate one: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`
  **Must be a different random value from whatever's in the site server's own `.env`.**
- `CLOUD_SYNC_API_KEY=` — generate the same way. **This exact value must also be put into the site
  server's `.env`** (same setting name) — it's the shared secret the sync job uses to push data here.
- `ENV=production`
- `READ_ONLY=true`
- `CORS_ALLOWED_ORIGINS=https://brio.yourdomain.com`
- Leave `CLOUD_SYNC_URL` as-is here — that setting is only read on the site server.

```bash
# Run migrations to create the schema (empty — it fills up as the site server syncs to it)
.venv/bin/alembic upgrade head
exit  # back to root
cp /opt/brio/deploy/brio-backend.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now brio-backend
```

## 5. Deploy the frontend

```bash
cd /opt/brio/frontend
npm install
echo "VITE_API_BASE_URL=https://brio.yourdomain.com/api" > .env
npm run build
mkdir -p /var/www/brio
cp -r dist/* /var/www/brio/
```

## 6. Caddy (HTTPS)

```bash
cp /opt/brio/deploy/Caddyfile /etc/caddy/Caddyfile
# edit it: replace brio.yourdomain.com with your real domain
systemctl reload caddy
```
Visit `https://brio.yourdomain.com` — Caddy issues the certificate automatically on first request.

## 7. Back at the site server

In the site mini-PC's own `backend/.env`:
- `CLOUD_SYNC_URL=https://brio.yourdomain.com`
- `CLOUD_SYNC_API_KEY=` the same value you generated for the cloud's `.env` in step 4

```bash
cp /opt/brio/deploy/brio-sync.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now brio-sync
```

## 8. Verify

- `curl https://brio.yourdomain.com/api/health` → `{"status":"ok"}`
- Log in on the public site with an existing user — you should see real site data once the sync job
  has pushed at least once (every 5 minutes, or trigger one manually: on the site server,
  `python -m app.sync.outbox` run once).
- Confirm the cloud site is read-only: logged in as admin on the public site, try to edit anything —
  you should get "This is a read-only mirror."
- `https://brio.yourdomain.com/docs` should 404 (disabled in production).

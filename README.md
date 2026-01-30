# Flow Control MVP

MVP for lot/stage tracking, task manager, ETA, audit and Telegram alerts.

## Stack
- Backend: Django + DRF + SimpleJWT + Celery/Beat + Postgres + Redis
- Frontend: React + Vite (SPA)
- Reverse proxy: Caddy (TLS/autoredirect)
- Observability: JSON logs + Sentry hook

## Quick start (dev)
```bash
cp .env.example .env
# adjust env if needed
make dev  # docker compose dev (backend+celery+beat+redis+postgres+frontend)
make migrate
make seed  # creates manager/operator users and sample lot 229-001
```
Dev endpoints: API http://localhost:8000/api, docs http://localhost:8000/api/docs, frontend http://localhost:5173.

## Production (docker-compose)
```bash
cp .env.example .env  # set secrets, TELEGRAM_BOT_TOKEN, SENTRY_DSN, DOMAIN
make prod  # builds and launches backend/celery/beat/frontend/caddy/postgres/redis
make migrate
make seed
```
Caddy terminates TLS on `${DOMAIN}` and routes `/api` to backend, rest to frontend.

## Make targets
- `make dev` – run dev stack with hot reload
- `make prod` – run prod stack (detached)
- `make migrate` – apply Django migrations (dev compose)
- `make seed` – load demo data (manager/operator1/operator2, lot 229-001)
- `make backup` – run pg_dump via `infra/backup.sh`

## Telegram
1. Create bot via @BotFather and put token in `.env` (`TELEGRAM_BOT_TOKEN`).
2. Get `chat_id`: send a message to bot, hit `https://api.telegram.org/bot<token>/getUpdates` and copy `message.chat.id`.
3. In Django admin (`/admin`) set `telegram_chat_id` on user profile. Alerts fire on task assignment/reassignment, stage blocked/done, ETA red, missing daily output (19:00 server time).

## Deployment to Oracle VPS (Ubuntu)
1. **Prepare host**
   ```bash
   sudo apt update && sudo apt install -y ca-certificates curl gnupg
   sudo install -m 0755 -d /etc/apt/keyrings
   curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
   echo \
     "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
     $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list
   sudo apt update && sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
   sudo usermod -aG docker $USER
   sudo ufw allow 22 && sudo ufw allow 80 && sudo ufw allow 443 && sudo ufw enable
   ```
   Re-login to pick up docker group.
2. **Copy repo and env**
   ```bash
   git clone <this repo> ~/flow-control
   cd ~/flow-control
   cp .env.example .env  # edit secrets, DOMAIN, DB creds
   ```
3. **Start stack**
   ```bash
   make prod
   make migrate
   make seed
   ```
4. **TLS/Domain**
   - Point DNS A record of `${DOMAIN}` to the VPS IP.
   - Caddy auto-requests Let’s Encrypt when `${DOMAIN}` is set in `.env` (fallback is :80 without TLS).

## Backups & restore
- Cron suggestion (host): `0 3 * * * BACKUP_DIR=/var/backups/app /bin/bash /home/<user>/flow-control/infra/backup.sh`
- Backup retention default 14 days. Files land in `/var/backups/app/backup-*.sql`.
- Restore example:
  ```bash
  docker compose -f infra/docker-compose.prod.yml exec -T db dropdb -U $POSTGRES_USER $POSTGRES_DB
  docker compose -f infra/docker-compose.prod.yml exec -T db createdb -U $POSTGRES_USER $POSTGRES_DB
  docker compose -f infra/docker-compose.prod.yml exec -T db psql -U $POSTGRES_USER $POSTGRES_DB < /var/backups/app/backup-20250101-000000.sql
  ```

## Tests
Minimal checks in `backend/apps/production/tests`:
- Blocked stage requires blocker task
- Daily output unique per stage/date
- ETA turns red when deadline is crossed
Run: `docker compose -f infra/docker-compose.dev.yml run --rm backend python manage.py test`.

## API
- JWT auth: `POST /api/auth/token/` (username/password) -> access/refresh
- OpenAPI schema: `/api/schema` and Swagger UI `/api/docs`
- Key resources: Lots, Stages, Tasks, Comments, Daily outputs, Dashboard

## Notes
- Optimistic locking: send `If-Unmodified-Since` header with `updated_at` value when PATCHing stages/tasks.
- Celery `missing_daily_output_reminder` scheduled at 19:00 server time. Celery eager mode is on by default for local/dev; set `CELERY_TASK_ALWAYS_EAGER=false` in `.env` for real queues.

#!/usr/bin/env bash
set -euo pipefail
BACKUP_DIR=${BACKUP_DIR:-/var/backups/app}
KEEP_DAYS=${KEEP_DAYS:-14}
POSTGRES_USER=${POSTGRES_USER:-postgres}
POSTGRES_DB=${POSTGRES_DB:-app}
COMPOSE_FILE=${COMPOSE_FILE:-./infra/docker-compose.prod.yml}

mkdir -p "$BACKUP_DIR"
STAMP=$(date +%Y%m%d-%H%M%S)
FILE="$BACKUP_DIR/backup-$STAMP.sql"

echo "Creating backup to $FILE"
docker compose -f "$COMPOSE_FILE" exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > "$FILE"
find "$BACKUP_DIR" -type f -mtime +"$KEEP_DAYS" -delete
echo "Backup complete"

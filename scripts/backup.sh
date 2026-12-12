#!/usr/bin/env bash
# Sauvegarde PostgreSQL (docker compose). Chiffrement optionnel : export BACKUP_PASSPHRASE='...' avant l'appel.
set -euo pipefail
cd "$(dirname "$0")/.."
getv() { grep -E "^$1=" .env | head -n1 | cut -d= -f2-; }
USER_DB=$(getv POSTGRES_USER); NAME_DB=$(getv POSTGRES_DB)
mkdir -p backups
f="backups/greenlens-$(date +%Y%m%d-%H%M%S).sql.gz"
docker compose exec -T db pg_dump -U "$USER_DB" "$NAME_DB" | gzip > "$f"
if [ -n "${BACKUP_PASSPHRASE:-}" ]; then
  openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_PASSPHRASE -in "$f" -out "$f.enc"
  rm "$f"; f="$f.enc"
fi
echo "Sauvegarde créée : $f (contient des données personnelles : à garder privée)"

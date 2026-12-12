#!/usr/bin/env bash
# Test de restauration : restaure la dernière sauvegarde dans une base temporaire et compte les lignes.
set -euo pipefail
cd "$(dirname "$0")/.."
getv() { grep -E "^$1=" .env | head -n1 | cut -d= -f2-; }
U=$(getv POSTGRES_USER); TMP=greenlens_restore_test
f=$(ls -1t backups/greenlens-*.sql.gz* 2>/dev/null | head -n1 || true)
[ -n "$f" ] || { echo "Aucune sauvegarde trouvée."; exit 1; }
reader() { case "$f" in *.enc) openssl enc -d -aes-256-cbc -pbkdf2 -pass env:BACKUP_PASSPHRASE -in "$f" | gunzip;; *) gunzip -c "$f";; esac; }
psql_() { docker compose exec -T db psql -U "$U" "$@"; }
psql_ -d postgres -c "DROP DATABASE IF EXISTS $TMP" -c "CREATE DATABASE $TMP"
reader | psql_ -d "$TMP" -v ON_ERROR_STOP=1 -q > /dev/null
echo "Restauration de $f réussie. Contrôle :"
psql_ -d "$TMP" -t -c "SELECT 'users=' || count(*) FROM users" -c "SELECT 'plants=' || count(*) FROM plants"
psql_ -d postgres -c "DROP DATABASE $TMP" > /dev/null
echo "OK : la sauvegarde est restaurable."

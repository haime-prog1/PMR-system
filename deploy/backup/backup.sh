#!/bin/sh
# Nightly database dump + media archive inside the backup container.
# Keeps BACKUP_KEEP_DAYS days of backups in /backups; older ones are pruned.
# Copy /backups to off-server storage as part of the agency's backup routine.
set -eu
KEEP_DAYS="${BACKUP_KEEP_DAYS:-30}"
while true; do
  STAMP="$(date +%Y%m%d-%H%M%S)"
  pg_dump --format=custom --file="/backups/db-$STAMP.dump"
  tar -czf "/backups/media-$STAMP.tar.gz" -C /media .
  find /backups -maxdepth 1 -type f \( -name 'db-*.dump' -o -name 'media-*.tar.gz' \) -mtime +"$KEEP_DAYS" -delete
  echo "backup $STAMP done"
  sleep 86400
done

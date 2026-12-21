#!/bin/sh
# Instructions v1.0, C7: daily database backup, kept 14 days, and a weekly test restore into a temporary container.
# Installed on the EC2 host as /opt/tickerapp/tickerapp-db-backup.sh and run by tickerapp-db-backup.timer.
# Run with --test-restore to test a restore now.
set -eu
DIR=/opt/tickerapp-backups/daily
KEEP_DAYS=14
DB=tickerapp-db-1
mkdir -p "$DIR"
FILE="$DIR/tickerapp-$(date +%Y%m%d-%H%M).dump"

docker exec "$DB" sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$FILE.part"
mv "$FILE.part" "$FILE"
ENTRIES=$(docker exec -i "$DB" pg_restore -l < "$FILE" | grep -c "TABLE DATA" || true)
if [ "$ENTRIES" -lt 10 ]; then echo "$(date -Is) backup $FILE looks incomplete ($ENTRIES tables)"; exit 1; fi
echo "$(date -Is) backup $FILE $(du -h "$FILE" | cut -f1) $ENTRIES tables"
find "$DIR" -name 'tickerapp-*.dump' -mtime +"$KEEP_DAYS" -delete

if [ "$(date +%u)" = 7 ] || [ "${1:-}" = "--test-restore" ]; then
  NAME=tickerapp-restore-test
  IMAGE=$(docker inspect -f '{{.Config.Image}}' "$DB")
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --name "$NAME" -e POSTGRES_PASSWORD=restore-test -e POSTGRES_DB=restore --memory 256m "$IMAGE" >/dev/null
  trap 'docker rm -f "$NAME" >/dev/null 2>&1 || true' EXIT
  for _ in $(seq 1 60); do docker exec "$NAME" pg_isready -U postgres -d restore >/dev/null 2>&1 && break; sleep 2; done
  docker exec -i "$NAME" pg_restore -U postgres -d restore --no-owner --no-privileges < "$FILE" || true
  USERS=$(docker exec "$NAME" psql -U postgres -d restore -tAc "select count(*) from backend_user")
  TRADES=$(docker exec "$NAME" psql -U postgres -d restore -tAc "select count(*) from backend_trade")
  echo "$(date -Is) test restore of $FILE: $USERS users, $TRADES trades"
  [ "$USERS" -gt 0 ]
fi

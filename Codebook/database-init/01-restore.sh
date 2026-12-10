

set -e

BACKUP_FILE="/backups/climate_visu.backup"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "Restoring Climate Visualization database"

pg_restore \
    --no-owner \
    --no-acl \
    --exit-on-error \
    --single-transaction \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    "$BACKUP_FILE"

echo "Database restoration completed successfully."

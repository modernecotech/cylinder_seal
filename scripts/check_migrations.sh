#!/usr/bin/env bash
# Never use the developer's PostgreSQL cluster or TCP port.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$(pg_config --bindir):$PATH"
scratch=$(mktemp -d)
export PGHOST="$scratch" PGPORT=5432 PGUSER="$(id -un)"
unset PGSERVICE PGDATABASE PGHOSTADDR
initdb --no-sync -D "$scratch/db" --no-locale --encoding=UTF8 -A trust >/dev/null
stop_test_cluster() {
    pg_ctl -D "$scratch/db" -m fast -w stop >/dev/null
    rm -rf -- "$scratch"
}
pg_ctl -D "$scratch/db" -o "-F -c listen_addresses='' -k $scratch" -l "$scratch/db.log" -w start
trap stop_test_cluster EXIT
export PGOPTIONS="-c client_min_messages=warning"
run_sql() {
    psql -X -q -v ON_ERROR_STOP=1 "$@"
}
createdb fresh
createdb upgraded
for migration in migrations/*.sql; do
    run_sql -d fresh --single-transaction -f "$migration"
    if [[ "$migration" == migrations/20260727000001_ordinary_payments.sql ]]; then
        # Simulate an operator edit before the default changes.
        run_sql -d upgraded -c "UPDATE restricted_categories SET notes='operator rule' WHERE category='textiles'"
    fi
    run_sql -d upgraded --single-transaction -f "$migration"
done
for db in fresh upgraded; do
    pg_dump -d "$db" --schema-only --no-owner --no-privileges | sed '/^\\restrict /d; /^\\unrestrict /d' > "$scratch/$db.schema"
done
diff -u "$scratch/fresh.schema" "$scratch/upgraded.schema"
[[ "$(run_sql -d upgraded -Atc "SELECT count(*) FROM restricted_categories WHERE category='textiles' AND is_active AND notes='operator rule'")" == 1 ]]
[[ "$(run_sql -d fresh -Atc "SELECT count(*) FROM restricted_categories WHERE category IN ('textiles','food','household_goods') AND is_active")" == 0 ]]
run_sql -d fresh -f crates/cs-tests/tests/payment_defaults.sql
echo "Fresh schema and upgraded fixture agree. The edited rule survived."

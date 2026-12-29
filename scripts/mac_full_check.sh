#!/usr/bin/env bash
# One-step check on the author's Mac: start MySQL if needed, install the Python
# packages if missing, run all automated tests with a log, then start the app.
cd "$(dirname "$0")/.."
[ -n "${TSR_DB_PASSWORD:-}" ] && export MYSQL_PWD="$TSR_DB_PASSWORD"
MYSQL="mysql -u ${TSR_DB_USER:-root}"
if ! $MYSQL -e "SELECT 1" >/dev/null 2>&1; then
  echo "Starting MySQL ..."
  ( mysqld --datadir="$HOME/mysql_data" --socket=/tmp/mysql.sock --port=3306 --mysqlx=OFF \
      > "$HOME/mysql_data/server.log" 2>&1 & )
  for i in $(seq 1 30); do $MYSQL -e "SELECT 1" >/dev/null 2>&1 && break; sleep 1; done
fi
$MYSQL -e "SELECT 1" >/dev/null 2>&1 || { echo "MySQL is not reachable as root. Start MySQL and run again."; exit 1; }
python3 -c "import flask, pymysql, pytest" 2>/dev/null || python3 -m pip install --quiet flask pymysql pytest
version=$($MYSQL -N -e "SELECT VERSION()")
label="v3_mac_mysql_${version%%-*}"
echo "Running all automated tests on MySQL ${version} ..."
bash scripts/run_tests.sh "$label" > /dev/null
tail -20 "evidence/test_run_${label}.txt"
echo
echo ">>> Test log saved to evidence/test_run_${label}.txt"
echo
exec bash run_app.sh

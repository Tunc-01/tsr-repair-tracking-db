#!/usr/bin/env bash
# Starts the TSR web application on macOS or Linux.
# Uses its own demo database tsr_app (the midterm database tsr_db is not touched).
# Optional: TSR_DB_USER, TSR_DB_PASSWORD (MySQL account), TSR_PORT (default 5050).
cd "$(dirname "$0")"
PORT="${TSR_PORT:-5050}"
[ -n "${TSR_DB_PASSWORD:-}" ] && export MYSQL_PWD="$TSR_DB_PASSWORD"
MYSQL="mysql -u ${TSR_DB_USER:-root}"

# 1) MySQL must be running
if ! $MYSQL -e "SELECT 1" >/dev/null 2>&1 && [ -d "$HOME/mysql_data" ] && command -v mysqld >/dev/null; then
  echo "Starting MySQL ..."
  ( mysqld --datadir="$HOME/mysql_data" --socket=/tmp/mysql.sock --port=3306 --mysqlx=OFF \
      > "$HOME/mysql_data/server.log" 2>&1 & )
  for i in $(seq 1 30); do $MYSQL -e "SELECT 1" >/dev/null 2>&1 && break; sleep 1; done
fi
$MYSQL -e "SELECT 1" >/dev/null || { echo "MySQL is not reachable. Start MySQL; if the account has a password, set TSR_DB_USER and TSR_DB_PASSWORD."; exit 1; }

# 2) Python packages
python3 -c "import flask, pymysql" 2>/dev/null || python3 -m pip install --quiet flask pymysql

# 3) Fresh demo database from the setup schema and the sample data
sed 's/tsr_db/tsr_app/g' sql/schema.sql | $MYSQL && sed 's/tsr_db/tsr_app/g' sql/seed.sql | $MYSQL || exit 1
echo "Database tsr_app is ready (MySQL $($MYSQL -N -e 'SELECT VERSION()'))."

# 4) Start the application
echo "TSR is running at http://127.0.0.1:${PORT}  (stop with Ctrl+C)"
( sleep 2; command -v open >/dev/null && open "http://127.0.0.1:${PORT}" ) &
TSR_DB=tsr_app TSR_PORT="$PORT" python3 app/app.py

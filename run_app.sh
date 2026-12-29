#!/usr/bin/env bash
# Starts the TSR web application on macOS or Linux.
# Uses its own demo database tsr_app (the midterm database tsr_db is not touched).
cd "$(dirname "$0")"
MYSQL="mysql -u root"

# 1) MySQL must be running
if ! $MYSQL -e "SELECT 1" >/dev/null 2>&1; then
  echo "Starting MySQL ..."
  ( mysqld --datadir="$HOME/mysql_data" --socket=/tmp/mysql.sock --port=3306 --mysqlx=OFF \
      > "$HOME/mysql_data/server.log" 2>&1 & )
  for i in $(seq 1 30); do $MYSQL -e "SELECT 1" >/dev/null 2>&1 && break; sleep 1; done
fi
$MYSQL -e "SELECT 1" >/dev/null 2>&1 || { echo "MySQL is not reachable as root. Start MySQL and run again."; exit 1; }

# 2) Python packages
python3 -c "import flask, pymysql" 2>/dev/null || python3 -m pip install --quiet flask pymysql

# 3) Fresh demo database from the setup schema and the sample data
sed 's/tsr_db/tsr_app/g' sql/schema.sql | $MYSQL && sed 's/tsr_db/tsr_app/g' sql/seed.sql | $MYSQL || exit 1
echo "Database tsr_app is ready (MySQL $($MYSQL -N -e 'SELECT VERSION()'))."

# 4) Start the application
echo "TSR is running at http://127.0.0.1:5000  (stop with Ctrl+C)"
( sleep 2; command -v open >/dev/null && open http://127.0.0.1:5000 ) &
TSR_DB=tsr_app python3 -c "from app.app import app; app.run(host='127.0.0.1', port=5000)"

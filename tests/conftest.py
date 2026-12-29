"""Shared test fixtures.

Every test starts from the same initial conditions: the database tsr_test is
dropped and rebuilt from sql/schema.sql and sql/seed.sql before each test.
"""
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEST_DB = "tsr_test"
os.environ["TSR_DB"] = TEST_DB          # the app under test uses the test database
sys.path.insert(0, str(ROOT))

from app import db as app_db            # noqa: E402
from app.app import create_app          # noqa: E402

MYSQL_CMD = shlex.split(os.environ.get("TSR_MYSQL", "mysql -u " + os.environ.get("TSR_DB_USER", "root")))
if os.environ.get("TSR_DB_PASSWORD"):   # let the mysql client use the same password as the app
    os.environ.setdefault("MYSQL_PWD", os.environ["TSR_DB_PASSWORD"])


def load_sql(filename):
    sql = (ROOT / "sql" / filename).read_text(encoding="utf-8").replace("tsr_db", TEST_DB)
    subprocess.run(MYSQL_CMD, input=sql, text=True, check=True, capture_output=True)


@pytest.fixture(autouse=True)
def fresh_database():
    load_sql("schema.sql")
    load_sql("seed.sql")
    yield


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def sql(query, args=None):
    """Read the database directly (independent of the application)."""
    conn = app_db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(query, args)
            return cur.fetchall()
    finally:
        conn.close()


def execute(query, args=None):
    """Write test data directly (preconditions only)."""
    conn = app_db.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(query, args)
        conn.commit()
    finally:
        conn.close()


def page(client, url):
    response = client.get(url)
    return response.status_code, response.get_data(as_text=True)

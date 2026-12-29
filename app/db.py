"""Database access for the TSR application (MySQL 8, PyMySQL)."""
import os

import pymysql
import pymysql.cursors

SOCKET_CANDIDATES = ("/tmp/mysql.sock", "/var/run/mysqld/mysqld.sock")


def connection_settings():
    """Read the connection settings from environment variables."""
    settings = {
        "user": os.environ.get("TSR_DB_USER", "root"),
        "password": os.environ.get("TSR_DB_PASSWORD", ""),
        "database": os.environ.get("TSR_DB", "tsr_app"),
        "charset": "utf8mb4",
        "cursorclass": pymysql.cursors.DictCursor,
        "autocommit": False,
    }
    socket = os.environ.get("TSR_DB_SOCKET")
    if not socket:
        socket = next((p for p in SOCKET_CANDIDATES if os.path.exists(p)), None)
    if socket:
        settings["unix_socket"] = socket
    else:
        settings["host"] = os.environ.get("TSR_DB_HOST", "127.0.0.1")
        settings["port"] = int(os.environ.get("TSR_DB_PORT", "3306"))
    return settings


def connect():
    return pymysql.connect(**connection_settings())


def error_message(exc):
    """Turn a MySQL error into the text shown to the user.

    Business-rule triggers raise SQLSTATE 45000 with a message that starts
    with the requirement ID (e.g. 'FR-06: ...'); constraint errors are shown
    with their MySQL text.
    """
    if isinstance(exc, pymysql.MySQLError) and len(exc.args) >= 2:
        return str(exc.args[1])
    return str(exc)

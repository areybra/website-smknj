"""Pastikan driver MySQL tersedia untuk backend database Django."""

try:
    import MySQLdb  # noqa: F401
except ImportError:
    import pymysql

    pymysql.install_as_MySQLdb()

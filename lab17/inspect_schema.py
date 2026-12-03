"""Показує таблиці SQLite: застосунок vs Django. Лише читає db.sqlite3."""
import sqlite3

con = sqlite3.connect("file:db.sqlite3?mode=ro", uri=True)
for (name,) in con.execute("select name from sqlite_master where type='table' order by 1"):
    owner = "застосунок monitoring" if name.startswith("monitoring_") else "Django/система"
    print(f"{name:32} {owner}")
print()
print(con.execute("select sql from sqlite_master where name='monitoring_device'").fetchone()[0])
print(con.execute("select app, name from django_migrations where app='monitoring'").fetchall())

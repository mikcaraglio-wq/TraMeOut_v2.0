"""Copy ALL data from the old SQLite file into the new PostgreSQL database.

Run it inside the backend container (it has the code, the libraries, the
SQLite file in /data and a network path to the "db" container):

    docker compose run --rm backend python -m app.migrate_sqlite_to_postgres

The SQLite file is only READ, never modified: it stays as your backup.

What the script does, in order:
  1. PRE-FLIGHT CHECKS on the SQLite data. SQLite is much more relaxed than
     PostgreSQL: it does not enforce text lengths (String(400)) and does not
     enforce foreign keys by default. Data that SQLite happily accepted can be
     REFUSED by PostgreSQL, so we look for it before copying anything.
  2. Creates the tables in PostgreSQL (empty).
  3. Copies table by table, in an order that respects foreign keys
     (athletes first, then activities, then the tables that point to them).
  4. Fixes the id counters ("sequences"), see reset_sequences() below.
  5. Verifies: row counts, total bytes of the raw recordings, last row.
  6. Prints how much space everything takes in SQLite vs PostgreSQL.

Options:
  --wipe           delete ALL tables in PostgreSQL first and start from zero
                   (use it to re-run after a failed or partial attempt)
  --skip-orphans   do not copy rows that point to a missing parent row
  --sqlite-path    default /data/TraMeOut.db
"""

from __future__ import annotations

import argparse
import contextlib
import math
import os
import sqlite3
import sys
from pathlib import Path

from sqlalchemy import (
    JSON,
    Integer,
    LargeBinary,
    String,
    create_engine,
    func,
    inspect,
    select,
    text,
)

from app import models  # noqa: F401  (importing it registers every table on Base)
from app.database import Base
from app.database import engine as pg_engine  # built from the DATABASE_URL variable

MB = 1024 * 1024


def fail(message: str) -> None:
    print(f"\nERROR: {message}", file=sys.stderr)
    sys.exit(1)


def scrub(value, counter: list):
    """PostgreSQL refuses NaN / Infinity inside JSON; replace them with null.

    (Python's json module writes NaN without complaint, SQLite doesn't care,
    but PostgreSQL's JSON parser rejects it.) `counter[0]` counts replacements.
    """
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        counter[0] += 1
        return None
    if isinstance(value, dict):
        return {k: scrub(v, counter) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub(v, counter) for v in value]
    return value


def fk_conditions(table):
    """'Parent row exists' conditions, used only with --skip-orphans."""
    return [fk.parent.in_(select(fk.column)) for fk in table.foreign_keys]


# --------------------------------------------------------------------------
# 1) Pre-flight checks
# --------------------------------------------------------------------------
def preflight(src, tables, skip_orphans: bool) -> list[str]:
    problems = []
    for table in tables:
        # Text longer than the column allows (PostgreSQL enforces it).
        for col in table.columns:
            if isinstance(col.type, String) and col.type.length:
                longest = src.scalar(select(func.max(func.length(col))))
                if longest and longest > col.type.length:
                    problems.append(
                        f"{table.name}.{col.name}: the longest value has {longest} "
                        f"characters but the column allows {col.type.length}"
                    )
        # Rows pointing to a parent that does not exist (PostgreSQL enforces it).
        if not skip_orphans:
            for fk in table.foreign_keys:
                orphans = src.scalar(
                    select(func.count())
                    .select_from(table)
                    .where(fk.parent.is_not(None), fk.parent.not_in(select(fk.column)))
                )
                if orphans:
                    problems.append(
                        f"{table.name}.{fk.parent.name}: {orphans} row(s) point to a "
                        f"missing row in {fk.column.table.name} "
                        f"(re-run with --skip-orphans to leave them out)"
                    )
    return problems


# --------------------------------------------------------------------------
# 3) Copy one table
# --------------------------------------------------------------------------
def copy_table(src_engine, table, skip_orphans: bool, nan_counter: list) -> None:
    conditions = fk_conditions(table) if skip_orphans else []

    # Tables with big values (raw recordings, JSON samples) are copied in small
    # batches so that memory stays low; the small tables in big batches.
    heavy = any(isinstance(c.type, (JSON, LargeBinary)) for c in table.columns)
    batch_size = 20 if heavy else 1000

    with src_engine.connect() as src, pg_engine.begin() as dst:
        # pg_engine.begin() = ONE transaction for the whole table: if anything
        # fails, this table is rolled back and nothing half-written remains.
        total = src.scalar(select(func.count()).select_from(table).where(*conditions))
        stmt = select(table).where(*conditions).execution_options(stream_results=True)
        done = 0
        for chunk in src.execute(stmt).partitions(batch_size):
            rows = []
            for record in chunk:
                row = dict(record._mapping)
                for name, value in row.items():
                    if isinstance(value, (dict, list)):
                        row[name] = scrub(value, nan_counter)
                rows.append(row)
            dst.execute(table.insert(), rows)
            done += len(rows)
            print(f"\r  {table.name:<20} {done:>7}/{total}", end="", flush=True)
        if total == 0:
            print(f"  {table.name:<20}       0/0", end="")
    print("  done")


# --------------------------------------------------------------------------
# 4) Fix the id counters
# --------------------------------------------------------------------------
def reset_sequences(tables) -> None:
    """Point each auto-increment counter just past the highest copied id.

    In PostgreSQL the next free id comes from a separate counter (a "sequence").
    We copied rows WITH their ids (1..N) but that counter still says "next = 1",
    so the first new activity would try id 1 and crash with a duplicate-key
    error. We set it to MAX(id)+1. This is the classic migration mistake.
    """
    with pg_engine.begin() as dst:
        for table in tables:
            pk = list(table.primary_key.columns)
            # Only plain integer ids; activity_raw/details/summary use the
            # activity id (a foreign key) as primary key, no counter involved.
            if len(pk) == 1 and isinstance(pk[0].type, Integer) and not pk[0].foreign_keys:
                col, tab = pk[0].name, table.name
                dst.execute(
                    text(
                        f"SELECT setval(pg_get_serial_sequence('{tab}', '{col}'), "
                        f'COALESCE((SELECT MAX("{col}") FROM "{tab}"), 0) + 1, false)'
                    )
                )
                print(f"  {tab}.{col}: next id set to max+1")


# --------------------------------------------------------------------------
# 5) Verification
# --------------------------------------------------------------------------
def verify(src_engine, tables, skip_orphans: bool) -> bool:
    print("\nVerification:")
    all_ok = True
    with src_engine.connect() as src, pg_engine.connect() as dst:
        for table in tables:
            conditions = fk_conditions(table) if skip_orphans else []
            problems = []

            n_src = src.scalar(select(func.count()).select_from(table).where(*conditions))
            n_dst = dst.scalar(select(func.count()).select_from(table))
            if n_src != n_dst:
                problems.append(f"row count differs: SQLite {n_src}, PostgreSQL {n_dst}")

            # Total bytes of binary columns must be identical.
            for col in table.columns:
                if isinstance(col.type, LargeBinary):
                    zero = 0
                    a = src.scalar(select(func.coalesce(func.sum(func.length(col)), zero)).where(*conditions))
                    b = dst.scalar(select(func.coalesce(func.sum(func.length(col)), zero)))
                    if a != b:
                        problems.append(f"{col.name}: total bytes differ ({a} vs {b})")

            # Compare the last row, column by column.
            pk = list(table.primary_key.columns)
            if n_dst and pk:
                row_s = src.execute(
                    select(table).where(*conditions).order_by(pk[0].desc()).limit(1)
                ).mappings().first()
                row_d = dst.execute(select(table).order_by(pk[0].desc()).limit(1)).mappings().first()
                if row_s is not None and row_d is not None:
                    for key in row_s.keys():
                        if scrub(row_s[key], [0]) != scrub(row_d[key], [0]):
                            problems.append(f"last row: column '{key}' differs")

            if problems:
                all_ok = False
                print(f"  FAIL  {table.name}")
                for p in problems:
                    print(f"        - {p}")
            else:
                print(f"  ok    {table.name:<20} {n_dst:>7} rows")
    return all_ok


# --------------------------------------------------------------------------
# 6) Size report
# --------------------------------------------------------------------------
def report_sizes(sqlite_path: str, tables) -> None:
    sqlite_per_table: dict[str, int] = {}
    try:
        with contextlib.closing(sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)) as c:
            # dbstat lists pages per table AND per index; join to attribute the
            # indexes to their table, like PostgreSQL's "total relation size".
            rows = c.execute(
                "SELECT m.tbl_name, SUM(d.pgsize) FROM dbstat d "
                "JOIN sqlite_master m ON m.name = d.name GROUP BY m.tbl_name"
            ).fetchall()
            sqlite_per_table = {name: size for name, size in rows}
    except sqlite3.Error:
        pass  # this SQLite build has no 'dbstat': we just skip the per-table column

    with pg_engine.connect() as dst:
        pg_rows = dst.execute(
            text(
                "SELECT c.relname, pg_total_relation_size(c.oid) "
                "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE c.relkind = 'r' AND n.nspname = 'public'"
            )
        ).all()
        pg_per_table = {name: size for name, size in pg_rows}
        pg_total = dst.scalar(text("SELECT pg_database_size(current_database())"))

    print("\nSpace used (MB, including indexes; PostgreSQL also includes compressed TOAST data):")
    print(f"  {'table':<20} {'SQLite':>10} {'PostgreSQL':>12}")
    for table in sorted(tables, key=lambda t: -pg_per_table.get(t.name, 0)):
        s = sqlite_per_table.get(table.name)
        s_txt = f"{s / MB:10.1f}" if s is not None else f"{'n/a':>10}"
        print(f"  {table.name:<20} {s_txt} {pg_per_table.get(table.name, 0) / MB:12.1f}")
    print(f"  {'FILE / DATABASE':<20} {os.path.getsize(sqlite_path) / MB:10.1f} {pg_total / MB:12.1f}")
    print("  (the PostgreSQL total also includes ~8 MB of its own system catalogs)")


# --------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sqlite-path", default=os.getenv("SQLITE_PATH", "/data/TraMeOut.db"))
    ap.add_argument("--wipe", action="store_true")
    ap.add_argument("--skip-orphans", action="store_true")
    args = ap.parse_args()

    if pg_engine.dialect.name != "postgresql":
        fail(
            "DATABASE_URL does not point to PostgreSQL "
            f"(it is '{pg_engine.url.render_as_string(hide_password=True)}'). "
            "Run this through docker compose, which sets it."
        )
    if not Path(args.sqlite_path).is_file():
        fail(f"SQLite file not found: {args.sqlite_path}  (is it in the ./data folder?)")

    print(f"From: {args.sqlite_path}")
    print(f"To:   {pg_engine.url.render_as_string(hide_password=True)}\n")

    src_engine = create_engine(f"sqlite:///{args.sqlite_path}")
    existing = set(inspect(src_engine).get_table_names())
    tables = [t for t in Base.metadata.sorted_tables if t.name in existing]
    for t in Base.metadata.sorted_tables:
        if t.name not in existing:
            print(f"Note: table '{t.name}' does not exist in SQLite, it will stay empty.")

    # 1) pre-flight
    print("1/5 Checking the SQLite data for things PostgreSQL would refuse...")
    with src_engine.connect() as src:
        problems = preflight(src, tables, args.skip_orphans)
    if problems:
        print("\nProblems found:")
        for p in problems:
            print(f"  - {p}")
        fail("Fix these (or use the suggested option) and run again. Nothing was copied.")
    print("    all good.\n")

    # 2) target schema
    print("2/5 Preparing PostgreSQL tables...")
    if args.wipe:
        Base.metadata.drop_all(pg_engine)
        print("    existing tables dropped (--wipe).")
    Base.metadata.create_all(pg_engine)
    with pg_engine.connect() as dst:
        filled = [t.name for t in tables if dst.scalar(select(func.count()).select_from(t))]
    if filled:
        fail(
            f"PostgreSQL already contains data in: {', '.join(filled)}.\n"
            "       To start over from zero, run again with --wipe."
        )

    # 3) copy
    print("\n3/5 Copying (the big tables take a while)...")
    nan_counter = [0]
    for table in tables:
        copy_table(src_engine, table, args.skip_orphans, nan_counter)
    if nan_counter[0]:
        print(f"    note: {nan_counter[0]} NaN/Infinity value(s) inside JSON were replaced with null.")

    # 4) sequences + statistics
    print("\n4/5 Fixing id counters...")
    reset_sequences(tables)
    with pg_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("ANALYZE"))  # gives PostgreSQL's query planner fresh statistics

    # 5) verify + sizes
    print("\n5/5 Verifying...")
    ok = verify(src_engine, tables, args.skip_orphans)
    report_sizes(args.sqlite_path, tables)

    if not ok:
        fail("Verification found differences (see above). Do NOT switch over yet.")
    print(
        "\nMigration finished and verified. Your SQLite file was not touched.\n"
        "Next: docker compose up -d   (the app now runs on PostgreSQL)"
    )


if __name__ == "__main__":
    main()

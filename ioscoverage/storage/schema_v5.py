"""Transactional platform migration; only the caller chooses the database path."""

import sqlite3
import re


IOS_COLUMNS = (
    "coverage_binary", "bundle_id", "app_version", "bundle_version", "xcode_version",
    "swift_version", "main_executable_uuids_json", "debug_dylib_uuids_json",
    "dsym_uuids_json", "main_executable_sha256", "main_executable_size",
    "debug_dylib_sha256", "debug_dylib_size", "dsym_sha256", "dsym_size",
)


def migrate_v5(connection: sqlite3.Connection) -> None:
    """Rebuilds platform-sensitive tables atomically, preserving original column bytes."""
    # No parent table is renamed: references from Run/account/analysis tables stay intact.
    connection.execute("PRAGMA foreign_keys = OFF")
    try:
        connection.execute("BEGIN IMMEDIATE")
        for table in ("builds", "runs"):
            ddl = connection.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()[0]
            if (table == "builds" and "coverage_engine" in ddl) or (table == "runs" and "schema_version IN (1, 2)" in ddl):
                continue
            objects = connection.execute(
                "SELECT sql FROM sqlite_master WHERE tbl_name=? AND type IN ('index','trigger') AND sql IS NOT NULL",
                (table,),
            ).fetchall()
            columns = [row[1] for row in connection.execute("PRAGMA table_info(" + table + ")")]
            ddl = re.sub(r'CREATE TABLE (?:"?' + table + r'"?)', "CREATE TABLE " + table + "_v5", ddl, count=1)
            ddl = ddl.replace("CHECK(schema_version = 1)", "CHECK(schema_version IN (1, 2))")
            if table == "builds":
                for column in IOS_COLUMNS:
                    ddl = re.sub(r"(\b" + column + r" (?:TEXT|INTEGER)) NOT NULL", r"\1", ddl)
                end = ddl.rfind(")")
                required = [c for c in IOS_COLUMNS if not c.startswith("debug_dylib")]
                ios = " AND ".join(c + " IS NOT NULL" for c in required)
                android = " AND ".join(c + " IS NULL" for c in IOS_COLUMNS)
                ddl = ddl[:end] + ", platform TEXT NOT NULL DEFAULT 'ios', coverage_engine TEXT NOT NULL DEFAULT 'llvm', CHECK ((schema_version=1 AND platform='ios' AND coverage_engine='llvm' AND " + ios + ") OR (schema_version=2 AND platform='android' AND coverage_engine='jacoco' AND " + android + "))" + ddl[end:]
            connection.execute(ddl)
            names = ",".join(columns)
            connection.execute("INSERT INTO " + table + "_v5 (" + names + ") SELECT " + names + " FROM " + table)
            connection.execute("DROP TABLE " + table)
            connection.execute("ALTER TABLE " + table + "_v5 RENAME TO " + table)
            for row in objects:
                connection.execute(row[0])
        connection.execute("""CREATE TABLE IF NOT EXISTS project_platforms (
            project TEXT PRIMARY KEY, platform TEXT NOT NULL, coverage_engine TEXT NOT NULL,
            CHECK ((platform='ios' AND coverage_engine='llvm') OR
                   (platform='android' AND coverage_engine='jacoco'))
        )""")
        connection.execute("""CREATE TRIGGER IF NOT EXISTS project_platforms_immutable
            BEFORE UPDATE ON project_platforms BEGIN SELECT RAISE(ABORT, 'project_platform_is_immutable'); END""")
        connection.execute("""CREATE TRIGGER IF NOT EXISTS coverage_cycles_project_immutable
            BEFORE UPDATE OF project ON coverage_cycles WHEN OLD.project IS NOT NEW.project
            BEGIN SELECT RAISE(ABORT, 'cycle_project_is_immutable'); END""")
        for table, columns in (("builds", ["id", "cycle_id", "schema_version", "platform", "coverage_engine", "bundle_id", "app_version", "bundle_version", "xcode_version", "swift_version", "created_at"]),
                               ("runs", ["id", "cycle_id", "build_id", "schema_version", "device_id", "process_id", "launch_id", "captured_at", "received_at", "metadata_sha256", "metadata_json", "payload_sha256", "payload_size"])):
            condition = " OR ".join("OLD." + c + " IS NOT NEW." + c for c in columns)
            connection.execute("CREATE TRIGGER IF NOT EXISTS " + table + "_identity_v5_immutable BEFORE UPDATE ON " + table + " WHEN " + condition + " BEGIN SELECT RAISE(ABORT, 'identity_is_immutable'); END")
        if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise sqlite3.IntegrityError("migration foreign key check failed")
        connection.execute("PRAGMA user_version = 5")
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.execute("PRAGMA foreign_keys = ON")

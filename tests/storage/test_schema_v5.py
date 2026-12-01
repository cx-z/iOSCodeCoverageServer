"""Interrupted v4-to-v5 migration and exact old-column preservation checks."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from ioscoverage.storage.schema_v5 import migrate_v5


class SchemaV5Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = sqlite3.connect(str(Path(self.temp.name) / "v4.db"))
        self.addCleanup(self.db.close)
        self.db.executescript((Path(__file__).parents[1] / "fixtures/schema_v4.sql").read_text())
        self.db.execute("INSERT INTO coverage_cycles VALUES ('c',1,'app',NULL,NULL,'main','base','head','active','created','updated')")
        columns = self.db.execute("PRAGMA table_info(builds)").fetchall()
        values = {row[1]: (1 if row[2] == 'INTEGER' else 'original-' + row[1]) for row in columns}
        values.update(id='b', cycle_id='c', schema_version=1, coverage_binary='main_executable', artifact_state='ready')
        self.db.execute("INSERT INTO builds (" + ','.join(values) + ") VALUES (" + ','.join('?' for _ in values) + ")", tuple(values.values()))
        self.db.execute("INSERT INTO runs VALUES ('r','c','b',1,'device','12','launch','captured','received','meta-sha','{}','payload-sha',3,'uploaded',1,NULL)")
        self.db.commit()
        self.db.execute("PRAGMA foreign_keys=ON")
        self.columns = {table: [row[1] for row in self.db.execute('PRAGMA table_info(' + table + ')')] for table in ('coverage_cycles','builds','runs')}

    def rows(self):
        return {table: self.db.execute('SELECT ' + ','.join(columns) + ' FROM ' + table).fetchall() for table,columns in self.columns.items()}

    def test_migration_preserves_old_columns_foreign_keys_and_triggers(self):
        before = self.rows()
        migrate_v5(self.db)
        self.assertEqual(self.rows(), before)
        self.assertEqual(self.db.execute('PRAGMA user_version').fetchone()[0], 5)
        self.assertEqual(self.db.execute('PRAGMA foreign_keys').fetchone()[0], 1)
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(), [])
        for sql in ("UPDATE builds SET manifest_sha256='changed'", "UPDATE builds SET git_sha='changed'", "UPDATE builds SET created_at='changed'", "UPDATE runs SET build_id='changed'", "UPDATE coverage_cycles SET base_sha='changed'"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)
        self.db.rollback()
        migrate_v5(self.db)
        self.assertEqual(self.rows(), before)

    def test_mid_migration_interruption_rolls_back_schema_data_and_version(self):
        before = self.rows()
        schema = self.db.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall()
        self.db.set_authorizer(lambda action, name, *rest: sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_DROP_TABLE and name == 'runs' else sqlite3.SQLITE_OK)
        with self.assertRaises(sqlite3.DatabaseError):
            migrate_v5(self.db)
        self.db.set_authorizer(lambda *args: sqlite3.SQLITE_OK)
        self.assertEqual(self.rows(), before)
        self.assertEqual(self.db.execute('SELECT type,name,sql FROM sqlite_master ORDER BY name').fetchall(), schema)
        self.assertEqual(self.db.execute('PRAGMA user_version').fetchone()[0], 4)
        self.assertEqual(self.db.execute('PRAGMA foreign_keys').fetchone()[0], 1)
        migrate_v5(self.db)
        self.assertEqual(self.rows(), before)

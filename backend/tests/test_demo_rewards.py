"""데모 지급을 메모리 DB로 검증한다. 실제 DB에는 접속하지 않는다."""
import os
import sqlite3
import unittest
from unittest.mock import patch

import books_repo as books


class DemoRewardTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        self.conn.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.conn.executescript('''
            CREATE TABLE books (id INTEGER PRIMARY KEY, user_id INTEGER, kind TEXT);
            CREATE TABLE entries (id INTEGER PRIMARY KEY, book_id INTEGER, status TEXT,
                saved_at TEXT, edited_at TEXT, draft_text TEXT, draft_saved_at TEXT,
                draft_mode TEXT, draft_seq INTEGER);
            CREATE TABLE sentences (entry_id INTEGER, seq INTEGER);
            CREATE TABLE clothes (id INTEGER PRIMARY KEY);
            CREATE TABLE user_clothes (user_id INTEGER, clothes_id INTEGER, acquired_at TEXT,
                PRIMARY KEY (user_id, clothes_id));
            INSERT INTO books VALUES (1, 10, 'diary'), (2, 10, 'fairy');
            INSERT INTO entries (id, book_id, status) VALUES
                (1, 1, 'writing'), (2, 2, 'writing'), (3, 1, 'writing');
            INSERT INTO sentences VALUES (1, 1), (2, 1);
            INSERT INTO clothes VALUES (1), (2), (3);
            INSERT INTO user_clothes VALUES (10, 1, 'original');
        ''')
        env = patch.dict(os.environ, {'DEMO_UNLOCK_ALL_CLOTHES': '1'})
        env.start()
        self.addCleanup(env.stop)
        transaction = patch.object(books.db, 'run_in_transaction', self.transaction)
        transaction.start()
        self.addCleanup(transaction.stop)

    def execute(self, sql, params=None):
        return self.conn.execute(sql.replace('INSERT IGNORE', 'INSERT OR IGNORE'), params or {}).rowcount

    def query(self, sql, params=None):
        return [dict(row) for row in self.conn.execute(sql, params or {})]

    def transaction(self, fn):
        with self.conn:
            return fn(self)

    def owned(self, uid=10):
        return self.query('SELECT * FROM user_clothes WHERE user_id = :uid', {'uid': uid})

    def test_diary_and_fairy_save_unlock_all_without_duplicates(self):
        for eid in (1, 2):
            with self.subTest(entry=eid):
                self.conn.execute('DELETE FROM user_clothes WHERE clothes_id != 1')
                self.conn.commit()
                books.complete_entry(10, eid)
                books.complete_entry(10, eid)
                self.assertEqual(len(self.owned()), 3)
        self.assertEqual(self.owned()[0]['acquired_at'], 'original')
        self.assertEqual(self.owned(20), [])

    def test_disabled_or_missing_flag_does_not_grant(self):
        for value in ('0', '', 'false'):
            with patch.dict(os.environ, {'DEMO_UNLOCK_ALL_CLOTHES': value}):
                books.complete_entry(10, 1)
                self.assertEqual(len(self.owned()), 1)
        with patch.dict(os.environ):
            os.environ.pop('DEMO_UNLOCK_ALL_CLOTHES', None)
            books.complete_entry(10, 2)
            self.assertEqual(len(self.owned()), 1)

    def test_empty_and_other_users_entries_cannot_grant(self):
        with self.assertRaises(books.BadRequest):
            books.complete_entry(10, 3)
        self.assertIsNone(books.complete_entry(20, 1))
        self.assertEqual(len(self.owned()), 1)
        self.assertEqual(self.owned(20), [])

    def test_grant_failure_rolls_back_entry_completion(self):
        self.conn.execute('DROP TABLE clothes')
        with self.assertRaises(sqlite3.OperationalError):
            books.complete_entry(10, 1)
        self.assertEqual(self.query('SELECT status FROM entries WHERE id = 1')[0]['status'], 'writing')


if __name__ == '__main__':
    unittest.main()

"""Bounded, owner-scoped demo history. No credentials are stored here."""
from datetime import datetime, timezone
import json
import sqlite3
import threading


def utc_now(): return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, owner TEXT, target TEXT, created TEXT, closed TEXT);
            CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY, run TEXT, payload TEXT);
            CREATE INDEX IF NOT EXISTS records_run ON records(run,id);
            CREATE INDEX IF NOT EXISTS runs_owner ON runs(owner,created);
        ''')
        self.db.commit()
        self.writes = 0

    def create(self, run, owner, target):
        with self.lock, self.db:
            self.db.execute('INSERT INTO runs VALUES(?,?,?,?,NULL)', (run, owner, target, utc_now()))

    def record(self, run, value):
        with self.lock, self.db:
            self.db.execute('INSERT INTO records(run,payload) VALUES(?,?)', (run, json.dumps(value)))
            self.writes += 1
            if self.writes % 100 == 0:
                self.db.execute('DELETE FROM records WHERE run=? AND id NOT IN (SELECT id FROM records WHERE run=? ORDER BY id DESC LIMIT 10000)', (run, run))

    def finish(self, run):
        with self.lock, self.db:
            self.db.execute('UPDATE runs SET closed=? WHERE id=?', (utc_now(), run))

    def history(self, owner):
        with self.lock:
            return [dict(zip(('id', 'target', 'created_at', 'closed_at'), row)) for row in
                    self.db.execute('SELECT id,target,created,closed FROM runs WHERE owner=? ORDER BY created DESC LIMIT 30', (owner,))]

    def export(self, owner, run):
        with self.lock:
            if not self.db.execute('SELECT 1 FROM runs WHERE owner=? AND id=?', (owner, run)).fetchone():
                raise ValueError('Recording not found for this browser session')
            records = [json.loads(row[0]) for row in self.db.execute(
                'SELECT payload FROM (SELECT id,payload FROM records WHERE run=? ORDER BY id DESC LIMIT 10000) ORDER BY id', (run,))]
            return {'format': 'seaguardian-recording-v1', 'run_id': run, 'exported_at': utc_now(),
                    'retention': 'Latest 10000 snapshots per run', 'records': records}

    def close(self):
        with self.lock: self.db.close()

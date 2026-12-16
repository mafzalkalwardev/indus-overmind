"""Small local thread index. Imported transcripts are never copied into prompts."""
import sqlite3,time,uuid
from pathlib import Path
from engine import git

class Threads:
    def __init__(self,home):
        self.db=sqlite3.connect(home/"threads.db")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS threads(id TEXT PRIMARY KEY,title TEXT,project TEXT,profile TEXT,updated INTEGER);
        CREATE TABLE IF NOT EXISTS turns(thread TEXT,role TEXT,body TEXT);
        CREATE INDEX IF NOT EXISTS by_thread ON turns(thread);
        """)
    def add(self,tid,project,profile,role,body):
        tid=tid or uuid.uuid4().hex
        title=" ".join(body.split())[:90]
        with self.db:
            self.db.execute("""INSERT INTO threads VALUES(?,?,?,?,?) ON CONFLICT(id)
                 DO UPDATE SET updated=excluded.updated,profile=excluded.profile""",
                 (tid,title,project,profile,time.time_ns()))
            self.db.execute("INSERT INTO turns VALUES(?,?,?)",(tid,role,body))
        return tid
    def recent(self,query=""):
        return self.db.execute("""SELECT id,title,project,profile FROM threads
            WHERE instr(lower(title||' '||project||' '||profile),lower(?))>0
            ORDER BY updated DESC LIMIT 50""",(query,)).fetchall()
    def turns(self,tid):
        return self.db.execute("SELECT role,body FROM turns WHERE thread=? ORDER BY rowid DESC LIMIT 40",(tid,)).fetchall()[::-1]
    def rename(self,tid,title):
        with self.db:
            self.db.execute("UPDATE threads SET title=? WHERE id=?",(title.strip()[:90],tid))

def apply_patch(root,base,patch):
    if not Path(patch).is_file() or not Path(patch).stat().st_size:
        raise ValueError("No changes to apply.")
    if git(root,"rev-parse","HEAD")!=base or git(root,"status","--porcelain"):
        raise ValueError("The project changed. Inspect the patch manually.")
    git(root,"apply","--check",str(patch))
    git(root,"apply",str(patch))

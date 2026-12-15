"""Private, local history. External transcripts are never used as agent context."""
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import zipfile
from datetime import datetime
from accounts import FLEET, HOME, NO_WINDOW, command, environment, status

def timestamp(value):
    try:
        return float(value)
    except (ValueError,TypeError):
        try:
            return datetime.fromisoformat(str(value).replace("Z","+00:00")).timestamp()
        except (ValueError,OverflowError,OSError):
            return time.time()

def entries(stream):
    """Decode a JSON list one conversation at a time."""
    decoder=json.JSONDecoder()
    buf=""
    started=False
    while True:
        chunk=stream.read(65536)
        buf+=chunk
        buf=buf.lstrip()
        if not started and buf:
            if not buf.startswith("["):
                raise ValueError("Choose a conversations JSON array.")
            started=True
            buf=buf[1:].lstrip()
        while buf:
            if buf.startswith("]"):
                return
            if buf.startswith(","):
                buf=buf[1:].lstrip()
                continue
            try:
                obj,end=decoder.raw_decode(buf)
            except json.JSONDecodeError:
                break
            yield obj
            buf=buf[end:].lstrip()
        if len(buf)>16000000:
            raise ValueError("Individual conversation exceeds 16 million characters.")
        if not chunk:
            raise ValueError("Incomplete JSON export.")

def transcript(obj):
    if "mapping" in obj:
        mapping=obj["mapping"]
        nodes=[]
        seen=set()
        key=obj.get("current_node")
        while key in mapping and key not in seen:
            seen.add(key)
            node=mapping[key]
            nodes.append(node)
            key=node.get("parent")
        messages=[n.get("message") for n in (reversed(nodes) if nodes else mapping.values())]
        source="ChatGPT"
    else:
        messages=obj.get("chat_messages",[])
        source="Claude"
    lines=[]
    for m in messages:
        if not m:
            continue
        role=(m.get("author") or {}).get("role") or m.get("sender")
        if role not in ("user","human","assistant") or (m.get("metadata") or {}).get("is_visually_hidden_from_conversation"):
            continue
        content=m.get("content") or []
        if isinstance(content,dict):
            content=content.get("parts",[])
        if isinstance(content,str):
            content=[content]
        text=m.get("text") or "\n".join(str(p.get("text","") if isinstance(p,dict) else p)
                    for p in content if isinstance(p,str) or isinstance(p,dict) and p.get("type","text")=="text")
        if text.strip():
            lines.append(("You" if role!="assistant" else source)+"\n"+text)
    return source,"\n\n".join(lines)

class Archive:
    def __init__(self,home=HOME):
        self.home=home
        home.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(home/"history.db",timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS history(
            id TEXT PRIMARY KEY, source TEXT, title TEXT, body TEXT, stamp REAL)""")

    def put(self,source,key,title,body,stamp=None):
        key=hashlib.sha256((source+"\0"+str(key or body)).encode()).hexdigest()
        self.db.execute("INSERT OR REPLACE INTO history VALUES(?,?,?,?,?)",
            (key,source,str(title or "Untitled")[:300],body,timestamp(stamp)))

    def find(self,query="",offset=0):
        return self.db.execute("""SELECT id,source,title,stamp FROM history
            WHERE instr(lower(source||' '||title||' '||body),lower(?))>0
            ORDER BY stamp DESC,id LIMIT 50 OFFSET ?""",(query,offset)).fetchall()

    def read(self,key):
        return self.db.execute("SELECT body FROM history WHERE id=?",(key,)).fetchone()[0]

    def import_file(self,path,account):
        count=0
        def parse(stream):
            nonlocal count
            for obj in entries(stream):
                source,body=transcript(obj)
                if body:
                    self.put(source+" · "+account,obj.get("conversation_id") or obj.get("uuid") or obj.get("id"),
                             obj.get("title") or obj.get("name"),body,obj.get("update_time") or obj.get("updated_at"))
                    count+=1
        with self.db:
            ext=path.suffix.lower()
            if ext==".zip":
                with zipfile.ZipFile(path) as z:
                    for item in z.infolist():
                        if re.fullmatch(r"conversations(?:[-_]\d+)?\.json",Path(item.filename).name,re.I):
                            with io.TextIOWrapper(z.open(item),encoding="utf-8-sig") as f:
                                parse(f)
            elif ext==".json":
                with path.open(encoding="utf-8-sig") as f:
                    parse(f)
            elif ext in (".md",".txt") and path.stat().st_size<=8000000:
                self.put(account,None,path.stem,path.read_text(encoding="utf-8-sig"),path.stat().st_mtime)
                count=1
            if not count:
                raise ValueError("No supported text conversations found. Choose conversations.json, a matching ZIP, or a short Markdown/text transcript.")
        return count

    def index_runs(self):
        with self.db:
            for path in (self.home/"runs").glob("*/journal.txt"):
                try:
                    info=path.with_name("record.json")
                    stamp=path.stat().st_mtime
                    key=path.parent.name
                    if self.db.execute("SELECT 1 FROM history WHERE id=? AND stamp=?",(key,stamp)).fetchone():
                        continue
                    data=json.loads(info.read_text(encoding="utf8")) if info.exists() else {}
                    body=path.read_text(encoding="utf8",errors="replace")
                    source=data.get("source","Legacy run")
                    title=data.get("prompt") or body[:120]
                    self.db.execute("INSERT OR REPLACE INTO history VALUES(?,?,?,?,?)",
                                    (key,source,title[:300],body,stamp))
                except (ValueError,OSError):
                    continue

    def tasks(self,name,page):
        if isinstance(page,list):
            page={"tasks":page}
        tasks=page.get("tasks",page.get("items"))
        if not isinstance(tasks,list):
            raise ValueError("Unsupported Codex Cloud response. Update Codex CLI.")
        with self.db:
            for t in tasks:
                tid=t.get("id") or t.get("task_id")
                if not tid:
                    raise ValueError("Cloud task ID missing")
                self.put("Codex Cloud · "+name,tid,t.get("title") or tid,
                         json.dumps(t,ensure_ascii=False,indent=2),t.get("updated_at") or t.get("created_at"))
        return len(tasks),page.get("next_cursor")

def cloud(name,*args):
    if FLEET.get(name)!="codex":
        raise ValueError("Choose a Codex profile")
    ok,detail=status(name)
    if not ok:
        raise RuntimeError(name+" · "+detail)
    cmd=command(name,"cloud",*args)
    if Path(cmd[0]).suffix.lower() in (".cmd",".bat"):
        raise ValueError("Cloud mode requires native Codex or the official npm package with Node.js.")
    r=subprocess.run(cmd,cwd=HOME,env=environment(name),capture_output=True,
                     stdin=subprocess.DEVNULL,encoding="utf8",errors="replace",
                     creationflags=NO_WINDOW,timeout=90)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout or "Codex Cloud failed")[-600:])
    return r.stdout.strip()

def submit(name,env,branch,prompt):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,160}",env) or not re.fullmatch(r"[\w./-]{1,200}",branch):
        raise ValueError("Check your Codex environment ID and branch.")
    if not prompt.strip() or len(prompt)>10000:
        raise ValueError("Enter a task of 1–10,000 characters.")
    return cloud(name,"exec","--env",env,"--branch",branch,"--",prompt)

import json
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from tkinter.scrolledtext import ScrolledText
import webbrowser
import time
from archive_store import Archive, cloud, submit
from accounts import FLEET, HOME

BG="#191b20"
PANEL="#282c33"
FG="#edf2fa"
MINT="#71e4c2"

def window(parent,primary,home=HOME):
    w=tk.Toplevel(parent,bg=BG)
    w.title("OVERMIND   /   Cloud & history")
    w.geometry("940x620")
    w.minsize(760,510)
    db=Archive(home)
    q=queue.Queue()
    working=False
    offset=0
    records=[]
    cursors={}
    profile=tk.StringVar(value=primary)
    note=tk.StringVar(value="Local history · Imported chats stay on this PC.")
    def row(p):
        f=tk.Frame(p,bg=BG)
        f.pack(fill="x",pady=4,padx=8)
        return f
    def text(p,s):
        tk.Label(p,text=s,bg=BG,fg=FG).pack(side="left",padx=4)
    def button(p,title,fn):
        tk.Button(p,text=title,command=fn,bg=PANEL,fg=FG,relief="flat",bd=0,padx=9,pady=5,
                  cursor="hand2").pack(side="left",padx=3)
    def field(p,initial,width):
        e=tk.Entry(p,bg=PANEL,fg=FG,insertbackground=MINT,width=width,bd=0)
        e.pack(side="left",padx=4,ipady=6)
        e.insert(0,initial)
        return e
    links=row(w)
    text(links,"Open in browser")
    for label,url in [("ChatGPT","https://chatgpt.com/"),("Codex","https://chatgpt.com/codex"),
                      ("Claude","https://claude.ai/"),("Cursor","https://cursor.com/agents")]:
        button(links,label,lambda url=url:webbrowser.open(url))
    tk.Label(w,textvariable=note,fg=MINT,bg=BG,anchor="w",wraplength=720).pack(side="bottom",fill="x",padx=12,pady=7)
    tabs=ttk.Notebook(w)
    tabs.pack(fill="both",expand=True,padx=10,pady=6)
    hist=tk.Frame(tabs,bg=BG)
    remote=tk.Frame(tabs,bg=BG)
    tabs.add(hist,text="  All history  ")
    tabs.add(remote,text="  Codex Cloud  ")
    def refresh(start=0):
        nonlocal records,offset
        records=db.find(search.get().strip(),start)
        offset=start
        listing.delete(0,"end")
        for _,source,title,stamp in records:
            try:
                date=time.strftime("%d %b %y",time.localtime(stamp))
            except (OSError,OverflowError,ValueError):
                date="—"
            listing.insert("end",date+"   "+source+"   /   "+" ".join(title.split())[:75])
        preview("Select a record to read it." if records else "No records found. Import a transcript or load Codex tasks.")
        page.configure(text=f"{start+1 if records else 0}–{start+len(records)}")
    def preview(body):
        viewer.configure(state="normal")
        viewer.delete("1.0","end")
        viewer.insert("end",body)
        viewer.configure(state="disabled")
        viewer.yview_moveto(0)
    def select(event=None):
        if listing.curselection():
            key,source,title,_=records[listing.curselection()[0]]
            preview(source+"\n"+title+"\n\n"+db.read(key))
    def begin(fn):
        nonlocal working
        if working:
            return
        working=True
        note.set("Working…")
        def worker():
            store=None
            try:
                store=Archive(home)
                result=fn(store)
                outcome=(True,result)
            except Exception as e:
                outcome=(False,str(e))
            finally:
                if store:
                    store.db.close()
            q.put(outcome)
        threading.Thread(target=worker,daemon=True).start()
    poll_timer=None
    def poll():
        nonlocal poll_timer
        nonlocal working
        if not q.empty():
            ok,msg=q.get()
            working=False
            if ok:
                if isinstance(msg,tuple):
                    name,count,token=msg
                    cursors[name]=token
                    msg=f"{count} tasks received from {name}." + (" Load older for more." if token else "")
                search.delete(0,"end")
                refresh()
                tabs.select(hist)
            else:
                messagebox.showerror("Cloud & history",msg,parent=w)
            note.set(msg[:160])
        if w.winfo_exists():
            poll_timer=w.after(160,poll)
    def load():
        if working:
            return
        path=filedialog.askopenfilename(parent=w,filetypes=[("Conversation exports","*.zip *.json *.md *.txt")])
        if not path:
            return
        account=simpledialog.askstring("Local import","Account label (for example Claude Pro or Cursor work).\nText will be stored locally in plaintext.",parent=w)
        if account and account.strip():
            begin(lambda store:str(store.import_file(Path(path),account.strip()[:60]))+" conversations processed.")
    bar=row(hist)
    search=field(bar,"",26)
    search.bind("<Return>",lambda e:refresh())
    button(bar,"Search",refresh)
    button(bar,"Import",load)
    button(bar,"Previous",lambda:refresh(max(0,offset-50)))
    button(bar,"Next",lambda:refresh(offset+50) if len(records)==50 else None)
    page=tk.Label(bar,bg=BG,fg=MINT)
    page.pack(side="left")
    split=tk.PanedWindow(hist,orient="vertical",bg=PANEL,sashwidth=6,bd=0)
    split.pack(fill="both",expand=True,padx=8,pady=6)
    box=tk.Frame(split,bg=PANEL)
    scroll=tk.Scrollbar(box)
    scroll.pack(side="right",fill="y")
    listing=tk.Listbox(box,height=8,exportselection=False,bg=PANEL,fg=FG,bd=0,
                       selectbackground=MINT,selectforeground=BG,yscrollcommand=scroll.set)
    listing.pack(fill="both",expand=True)
    scroll.config(command=listing.yview)
    listing.bind("<<ListboxSelect>>",select)
    split.add(box,minsize=75)
    body=tk.Frame(split,bg=BG)
    viewer=ScrolledText(body,width=40,height=10,wrap="word",bg=BG,fg=FG,bd=0,padx=10,pady=10)
    viewer.pack(fill="both",expand=True)
    split.add(body,minsize=100)

    def sync(older=False):
        name=profile.get()
        token=cursors.get(name) if older else None
        if older and not token:
            note.set("No older page available. Load recent tasks first.")
            return
        def fetch(store):
            args=["list","--json","--limit","20"]
            if token:
                args.extend(["--cursor",token])
            return (name,*store.tasks(name,json.loads(cloud(name,*args))))
        begin(fetch)

    def send():
        if working:
            return
        name=profile.get()
        env=target.get().strip()
        branch=ref.get().strip()
        prompt=editor.get("1.0","end").strip()
        if not env or not branch or not prompt:
            messagebox.showinfo("Cloud","Enter an environment ID, branch and task.",parent=w)
            return
        if not messagebox.askokcancel("Submit one Codex Cloud task?",
                f"{name}\nEnvironment: {env}\nBranch: {branch}\n\nUses your provider allowance. Only the task text is sent by OVERMIND. Check existing tasks before retrying after a timeout.",parent=w):
            return
        def dispatch(store):
            result=submit(name,env,branch,prompt)
            with store.db:
                store.put("Cloud submission · "+name,time.time_ns(),prompt[:100],
                          f"Environment: {env}\nBranch: {branch}\n\n{prompt}\n\n{result}")
            return "Submission command finished. Load recent tasks to check cloud progress."
        begin(dispatch)
    bar=row(remote)
    text(bar,"Profile")
    ttk.Combobox(bar,textvariable=profile,values=[n for n in FLEET if n.startswith("Codex")],
                 state="readonly",width=14).pack(side="left",padx=6)
    button(bar,"Load recent",sync)
    button(bar,"Load older",lambda:sync(True))
    text(row(remote),"Load task summaries into local history, 20 at a time. Open Codex in your browser for full threads.")
    text(row(remote),"New remote task   ·   Use a configured Codex Cloud environment. No local repository is required.")
    bar=row(remote)
    text(bar,"Environment ID")
    target=field(bar,"",32)
    text(bar,"Branch")
    ref=field(bar,"main",16)
    editor=ScrolledText(remote,bg=PANEL,fg=FG,insertbackground=MINT,width=32,height=7,wrap="word",bd=0,padx=12,pady=12)
    editor.pack(fill="both",expand=True,padx=12,pady=8)
    button(row(remote),"Submit to Codex Cloud",send)
    def close():
        if working:
            note.set("Wait for the current operation before closing.")
            return
        w.destroy()
    def release(event):
        if event.widget is w:
            db.db.close()
    w.bind("<Destroy>",release,add="+")
    w.protocol("WM_DELETE_WINDOW",close)
    begin(lambda store:store.index_runs() or "History loaded · Search by provider, profile or message.")
    def cancel_poll(event):
        if event.widget is w and poll_timer is not None:
            w.after_cancel(poll_timer)
    w.bind("<Destroy>",cancel_poll,add="+")
    poll()
    return w

"""Lightweight native desktop client."""
import json, os, queue, threading
import tkinter as tk
import subprocess
from pathlib import Path
from tkinter.scrolledtext import ScrolledText
from threads import Threads,apply_patch
from accounts import command as cli_command,environment
from tkinter import filedialog, messagebox, simpledialog
from accounts import WorkspaceCreditsError, clean_email, recoverable, finish_login, NUMBERED, identity, duplicate, candidate
from engine import Mission
from accounts import HOME, FLEET, INSTALL, executable, login, status

BG,RAIL,PANEL,FG,DIM,MINT="#202021","#171718","#303031","#f1f3f7","#adb5c2","#91dfcc"

def main():
    HOME.mkdir(parents=True,exist_ok=True)
    runs=HOME/"runs"
    runs.mkdir(exist_ok=True)
    prefs=HOME/"preferences.json"
    try:
        saved=json.loads(prefs.read_text(encoding="utf8"))
    except (OSError,ValueError):
        saved={}
    w=tk.Tk()
    w.title("INDUS OVERMIND")
    w.geometry(f"{min(1160,w.winfo_screenwidth()-50)}x{min(745,w.winfo_screenheight()-100)}")
    w.minsize(840,595)
    w.configure(bg=BG)
    w.option_add("*Font","{Segoe UI} 10")
    project=tk.StringVar(value=saved.get("project",""))
    check=tk.StringVar(value=saved.get("check","python -m unittest discover -v"))
    planner=tk.StringVar(value="Off")
    mode=tk.StringVar(value="Ask")
    cursor=tk.BooleanVar()
    selected={n:tk.BooleanVar(value=n==saved.get("primary","Codex 1")) for n in FLEET if n.startswith("Codex")}
    events=queue.Queue()
    active=None
    history=[]
    busy=False

    def row(parent,color=None,**opts):
        f=tk.Frame(parent,bg=color or parent["bg"])
        f.pack(fill="x",**opts)
        return f
    def label(parent,text,size=10,color=DIM):
        t=tk.Label(parent,text=text,font=("Segoe UI",size,"bold"),bg=parent["bg"],fg=color)
        t.pack(anchor="w",pady=3)
        return t
    def btn(parent,title,fn,accent=False,side="left"):
        b=tk.Button(parent,text=title,command=fn,bg=MINT if accent else PANEL,
            relief="flat",bd=0,padx=9,pady=5,fg=RAIL if accent else FG,
            activebackground=MINT,activeforeground=RAIL,cursor="hand2")
        b.pack(side=side,padx=2)
        return b
    def toggle(parent,name,var,radio=False):
        opts=dict(text=name,variable=var,selectcolor=PANEL,bg=RAIL,fg=FG,
                  activebackground=RAIL,activeforeground=MINT,anchor="w")
        t=tk.Radiobutton(parent,value=name,**opts) if radio else tk.Checkbutton(parent,**opts)
        t.pack(fill="x")
    def choose():
        path=filedialog.askdirectory()
        if path and path!=project.get() and reset():
            project.set(path)
    def reset():
        nonlocal active,tid
        if busy:
            return False
        if prompt.get("1.0","end").strip() and not messagebox.askyesno("New thread","Discard the current unsent draft?"):
            return False
        tid=None
        active=None
        history.clear()
        heading.set("New thread")
        state.configure(text="Ready   ·   "+primary.get())
        prompt.delete("1.0","end")
        clear_feed()
        feed.configure(state="normal")
        feed.insert("end","\n\n\nWhat should we work on?\n","title")
        feed.insert("end","\nAsk about code, plan a change, or build a patch.\n","hint")
        feed.configure(state="disabled")
        refresh()
        prompt.focus_set()
        return True
    panel=None
    notice=tk.StringVar(value="")
    checking=set()
    signing=None
    account_labels={}
    identities={}
    summaries={}
    scan_lock=threading.Lock()
    def repaint():
        if not panel or not panel.winfo_exists():
            return
        for n,line in account_labels.items():
            if n in checking or n==signing or n not in summaries:
                continue
            ok,detail=summaries[n]
            email=identities.get(n,"")
            match=duplicate(n,email,identities)
            line.configure(text=(email or detail)+("  ·  Same as "+match if match else ""),
                           fg=MINT if ok and not match else "#f5b66e")
    def use(n):
        if busy:
            return
        if n in selected:
            pick(n)
        elif n=="Cursor":
            cursor.set(True)
        else:
            planner.set(n)
        panel.destroy()

    def inspect(n):
        if n in checking or n==signing:
            return
        checking.add(n)
        account_labels[n].configure(text="Checking…",fg=DIM)
        def run():
            try:
                with scan_lock:
                    ok,info=status(n)
                    email=identity(n) if ok else ""
            except Exception as e:
                ok,info,email=False,str(e),""
            events.put(("status",n,ok,info,email))
        threading.Thread(target=run,daemon=True).start()

    def connect(n,device=False,recover=False):
        nonlocal signing
        if signing or busy:
            messagebox.showinfo("Accounts","Finish the current sign-in or mission first.",parent=panel)
            return
        if n in checking:
            return
        try:
            cli=executable(n)
            note=("Use the link and one-time code in the new Codex window. Keep the code private."
                  if device else "Complete sign-in in the new terminal or browser. Keep the terminal open.")
            if not recover and not messagebox.askokcancel("Connect "+n,cli+"\n\n"+note+
                "\n\nVerify the correct account in your browser. Use a subscription login.",parent=panel):
                return
            expected=""
            folder=None
            if n in NUMBERED:
                expected=simpledialog.askstring("Verify "+n,
                    "Current: "+(identities.get(n) or "unknown or signed out")+
                    "\nWhich ChatGPT email should be in "+n+"?\nUse the exact sign-in email. This check stays on this PC.",
                    parent=panel)
                if not expected or not expected.strip():
                    return
                if not clean_email(expected):
                    messagebox.showwarning(n,"Enter the exact email address for this slot.",parent=panel)
                    return
                for other in NUMBERED:
                    if other!=n and identities.get(other,"").casefold()==expected.strip().casefold():
                        messagebox.showwarning(n,"That email is already in "+other+". Choose a different email.",parent=panel)
                        return
                folder=recoverable(n) if recover else candidate(n)
            proc=None if recover else login(n,device,folder)
            signing=n
            account_labels[n].configure(text="Verifying…" if recover else "Waiting for provider…",fg=MINT)
            def wait():
                error=""
                try:
                    if proc and proc.wait():
                        raise ValueError("Login did not complete. Try Device code or update the CLI.")
                    if n in NUMBERED:
                        events.put(("verifying",n))
                        with scan_lock:
                            finish_login(n,folder,expected)
                except Exception as e:
                    error=str(e)
                events.put(("login",n,error))
            threading.Thread(target=wait,daemon=True).start()
        except Exception as e:
            messagebox.showerror(n,str(e),parent=panel)

    def accounts():
        nonlocal panel
        if panel and panel.winfo_exists():
            panel.lift()
            return
        panel=tk.Toplevel(w,bg=BG)
        panel.title("OVERMIND  /  Accounts")
        panel.transient(w)
        tk.Label(panel,textvariable=notice,wraplength=720,bg=BG,fg="#f5b66e").pack(fill="x")
        label(panel,"   Connect accounts",15,FG)
        label(panel,"   Codex local mirrors your usual CLI login. Use slots 1–4 for four distinct accounts.",10)
        label(panel,"   Wait for checks. Recover retries the latest saved login. Device code starts a fresh login.",9)
        for n in FLEET:
            bar=row(panel,padx=12,pady=4)
            tk.Label(bar,text=n,width=14,anchor="w",bg=BG,fg=FG).pack(side="left")
            line=account_labels[n]=tk.Label(bar,text="Not checked",width=41,wraplength=300,justify="left",anchor="w",bg=BG,fg=DIM)
            line.pack(side="left")
            try:
                executable(n)
                btn(bar,"Use",lambda n=n:use(n),side="right")
                btn(bar,"Check",lambda n=n:inspect(n),side="right")
                if n in NUMBERED:
                    btn(bar,"Recover",lambda n=n:connect(n,recover=True),side="right")
                if n in selected:
                    btn(bar,"Device code",lambda n=n:connect(n,True),side="right")
                btn(bar,"Sign in",lambda n=n:connect(n),side="right")
                if signing==n:
                    line.configure(text="Waiting for provider…")
            except RuntimeError:
                line.configure(text="CLI missing",fg="#f5b66e")
                btn(bar,"Setup help",lambda n=n:messagebox.showinfo(n,INSTALL[FLEET[n]],parent=panel),side="right")
        label(panel,"   Matching emails are highlighted. If no email is shown, identity is unverified.",9)
        btn(row(panel,pady=8),"Done",panel.destroy,True,"right")
        for n in FLEET:
            if account_labels[n]["text"]!="CLI missing":
                inspect(n)
    threads=Threads(HOME)
    tid=None
    records=[]
    model=tk.StringVar(value=saved.get("model",""))
    effort=tk.StringVar(value=saved.get("effort","default"))
    primary=tk.StringVar(value=saved.get("primary","Codex 1"))
    if primary.get() not in selected:
        primary.set("Codex 1")
    def pick(n):
        primary.set(n)
        for key,var in selected.items():
            var.set(key==n)
        saved["primary"]=n
        prefs.write_text(json.dumps(saved),encoding="utf8")
        state.configure(text=n+" selected   ·   "+(identities.get(n) or "Check sign-in under Accounts"))
    def archive():
        from cloud_ui import window
        window(w,primary.get(),HOME)
    def terminal(resume=False):
        try:
            name=primary.get()
            cwd=project.get() or str(HOME/"terminal")
            if not project.get():
                Path(cwd).mkdir(exist_ok=True)
            subprocess.Popen(cli_command(name,*(["resume"] if resume else [])),env=environment(name),
                             cwd=cwd,creationflags=subprocess.CREATE_NEW_CONSOLE)
        except Exception as e:
            messagebox.showerror("Codex CLI",str(e))
    def refresh(*_):
        nonlocal records
        records=threads.recent(filter_text.get())
        recent.delete(0,"end")
        for key,title,path,owner in records:
            recent.insert("end",title[:29]+("…" if len(title)>29 else ""))
        if tid:
            for i,r in enumerate(records):
                if r[0]==tid:
                    recent.selection_set(i)
                    break
    def open_thread(event):
        nonlocal tid,active
        if busy or not recent.curselection():
            return
        key,title,path,owner=records[recent.curselection()[0]]
        if tid==key:
            return
        if not reset():
            refresh()
            return
        tid=key
        project.set(path)
        pick(owner)
        heading.set(title)
        clear_feed()
        for role,msg in threads.turns(tid):
            show(role,msg)
            if role!="NOTICE":
                history.append(role+": "+msg[-1800:])
        del history[:-6]
        refresh()
    def rename():
        if tid:
            title=simpledialog.askstring("Rename thread","Thread title",initialvalue=heading.get())
            if title and title.strip():
                threads.rename(tid,title)
                heading.set(title.strip()[:90])
                refresh()
    def options():
        dialog=tk.Toplevel(w,bg=RAIL,padx=18,pady=12)
        dialog.title("Model and routing")
        dialog.transient(w)
        label(dialog,"Codex model ID   ·   blank uses CLI default")
        tk.Entry(dialog,textvariable=model,width=38,fg=FG,bg=PANEL,insertbackground=FG).pack(fill="x")
        label(dialog,"Reasoning effort")
        menu(dialog,effort,["default","low","medium","high","xhigh"]).pack(anchor="w")
        label(dialog,"Build team   ·   primary runs first")
        for n,v in selected.items():
            if n!=primary.get():
                toggle(dialog,n,v)
        label(dialog,"Optional Build planner")
        for n in ("Off","Claude Pro","Claude Ultra"):
            toggle(dialog,n,planner,True)
        toggle(dialog,"Cursor · review next Build",cursor)
        btn(row(dialog,pady=9),"Done",dialog.destroy,True)
    def review():
        if busy or not active or active.chat or not getattr(active,"passed",False):
            messagebox.showinfo("Changes","Complete a Build in this thread to review its patch.")
            return
        run=active
        patch=run.folder/"review.patch"
        if not patch.exists() or not patch.stat().st_size:
            messagebox.showinfo("Changes","No changes to review.")
            return
        dialog=tk.Toplevel(w,bg=BG)
        dialog.title("Review changes")
        dialog.geometry("850x580")
        box=ScrolledText(dialog,bg=BG,fg=FG,wrap="none",bd=0,font=("Consolas",10))
        box.pack(fill="both",expand=True)
        box.tag_configure("+",foreground=MINT)
        box.tag_configure("-",foreground="#fe9c9c")
        with patch.open("rb") as f:
            data=f.read(1000001)
        for line in data.decode(errors="replace").splitlines():
            box.insert("end",line+"\n",line[:1])
        box.config(state="disabled")
        def apply():
            if not messagebox.askyesno("Apply patch","Apply these changes locally to "+str(run.root)+"? No commit or push.",parent=dialog):
                return
            try:
                if busy or run is not active or patch.read_bytes()!=data:
                    raise ValueError("Review the current patch again.")
                base=json.loads((run.folder/"mission.json").read_text(encoding="utf8"))["base"]
                apply_patch(run.root,base,patch)
                state.configure(text="Applied locally   ·   Review your working tree")
                dialog.destroy()
            except Exception as e:
                messagebox.showerror("Changes",str(e),parent=dialog)
        if len(data)>1000000 or b"GIT binary patch" in data or b"Binary files " in data:
            label(dialog,"Large or binary patch · inspect manually in the run folder")
        else:
            btn(row(dialog,pady=8),"Apply locally",apply,True,"right")

    def menu(parent,var,values,fn=None):
        m=tk.OptionMenu(parent,var,*values,command=fn)
        m.configure(bg=PANEL,fg=FG,activebackground="#424244",activeforeground=FG,
                    highlightthickness=0,bd=0,relief="flat",cursor="hand2")
        m["menu"].configure(bg=PANEL,fg=FG,activebackground="#424244",activeforeground=FG)
        return m
    rail=tk.Frame(w,bg=RAIL,padx=12,pady=15,width=245)
    rail.pack(side="left",fill="y")
    rail.pack_propagate(False)
    label(rail,"  ◉    OVERMIND",12,FG)
    def nav(title,fn,footer=False):
        b=tk.Button(rail,text=title,command=fn,bg=RAIL,fg=FG,anchor="w",bd=0,
                    activebackground=PANEL,activeforeground=FG,padx=9,pady=6,cursor="hand2")
        b.pack(side="bottom" if footer else "top",fill="x")
        b.bind("<Enter>",lambda e:b.config(bg=PANEL))
        b.bind("<Leave>",lambda e:b.config(bg=RAIL))
    nav("＋    New thread",reset)
    nav("↗    Cloud & history",archive)
    nav("Accounts",accounts,True)
    nav("Model & routing",options,True)
    nav("Resume Codex CLI",lambda:terminal(True),True)
    nav("Open Codex CLI",terminal,True)
    label(rail,"  Projects",9)
    nav("＋    Open project",choose)
    for path in saved.get("projects",[])[:3]:
        nav("▱    "+Path(path).name[:22],lambda p=path:reset() and project.set(p))
    label(rail,"  Recent threads",9)
    filter_text=tk.StringVar()
    finder=tk.Entry(rail,textvariable=filter_text,bg=PANEL,fg=FG,insertbackground=FG,bd=0)
    finder.pack(fill="x",ipady=5,pady=4)
    recent=tk.Listbox(rail,bg=RAIL,fg=DIM,selectbackground="#363638",selectforeground=FG,
                      exportselection=False,activestyle="none",highlightthickness=0,bd=0,font=("Segoe UI",10))
    recent.pack(fill="both",expand=True)
    recent.bind("<<ListboxSelect>>",open_thread)
    filter_text.trace_add("write",refresh)
    body=tk.Frame(w,bg=BG,padx=18,pady=14)
    body.pack(fill="both",expand=True)
    top=row(body)
    heading=tk.StringVar(value="New thread")
    btn(top,"Review",review,side="right")
    btn(top,"Run folder",lambda:active and active.folder.exists() and os.startfile(active.folder),side="right")
    tk.Button(top,textvariable=heading,command=rename,bg=BG,fg=FG,bd=0,anchor="w",
              font=("Segoe UI",11,"bold"),cursor="hand2").pack(fill="x",expand=True)
    state=label(body,"Ready   ·   Choose an account below",9,DIM)
    bottom=row(body,side="bottom",pady=3)
    btn(bottom,"Project",choose)
    btn(bottom,"Clear",lambda:reset() and project.set(""),side="right")
    tk.Entry(bottom,textvariable=project,state="readonly",readonlybackground=BG,bd=0,
             fg=DIM).pack(side="left",fill="x",expand=True,padx=7)
    composer=row(body,PANEL,side="bottom",pady=5)
    actions=row(composer,side="bottom",padx=8,pady=8)
    testbar=tk.Frame(composer,bg=PANEL)
    tk.Label(testbar,text="Test",bg=PANEL,fg=DIM).pack(side="left")
    tk.Entry(testbar,textvariable=check,bg=BG,fg=FG,insertbackground=MINT,
             relief="flat").pack(side="left",expand=True,fill="x",ipady=4,padx=8)
    prompt=tk.Text(composer,height=3,width=30,bg=PANEL,fg=FG,insertbackground=FG,
                   padx=16,pady=13,bd=0,wrap="word",font=("Segoe UI",11))
    prompt.pack(fill="x")
    feed=ScrolledText(body,bg=BG,fg=FG,wrap="word",height=6,width=30,bd=0,
                 padx=18,pady=12,spacing2=5,font=("Segoe UI",11),state="disabled")
    feed.pack(fill="both",expand=True)
    feed.tag_configure("title",justify="center",font=("Segoe UI",21,"bold"),foreground=FG)
    feed.tag_configure("hint",justify="center",foreground=DIM)
    feed.tag_configure("user",background=PANEL,foreground=FG,lmargin1=42,lmargin2=42,spacing1=10,spacing3=10)
    feed.tag_configure("code",background=RAIL,font=("Consolas",10),foreground="#c5e6d3")
    feed.tag_configure("agent",foreground=MINT,font=("Segoe UI",9,"bold"))
    def clear_feed():
        feed.configure(state="normal")
        feed.delete("1.0","end")
        feed.configure(state="disabled")
    def show(who,msg):
        feed.configure(state="normal")
        if who=="YOU":
            feed.insert("end",msg+"\n","user")
        else:
            feed.insert("end",who+"\n","agent")
            for i,part in enumerate(msg.split("\x60\x60\x60")):
                feed.insert("end",part,"code" if i%2 else "")
            feed.insert("end","\n")
        feed.insert("end","\n")
        if int(feed.index("end").split(".")[0])>650:
            feed.delete("1.0","end-600lines")
        feed.configure(state="disabled")
        feed.see("end")
    def append(role,msg):
        nonlocal tid
        if not tid:
            clear_feed()
            heading.set(" ".join(msg.split())[:70])
        tid=threads.add(tid,project.get(),primary.get(),role,msg)
        show(role,msg)
        refresh()
    def change(value):
        if value=="Build":
            testbar.pack(fill="x",padx=10)
        else:
            testbar.pack_forget()
    menu(actions,mode,["Ask","Plan","Build"],change).pack(side="left")
    picker=menu(actions,primary,[*NUMBERED,"Codex local"],pick)
    picker.pack(side="left",padx=4)
    btn(actions,"⚙",options)
    w.bind("<Control-n>",lambda e:reset())
    w.bind("<Control-k>",lambda e:finder.focus_set())
    w.bind("<Control-o>",lambda e:choose())
    def launch():
        nonlocal active,busy
        if busy:
            return
        try:
            ask=mode.get()!="Build"
            names=[primary.get()]+[n for n,v in selected.items() if v.get() and n!=primary.get()]
            text=prompt.get("1.0","end").strip()
            if signing:
                raise ValueError("Finish signing in first.")
            if not names or (not ask and not project.get()) or not text:
                raise ValueError("Select Codex and type a message. Build also needs a Git project.")
            if ask:
                names=names[:1]
            plan=None if ask or planner.get()=="Off" else planner.get()
            review=not ask and cursor.get()
            used=([plan] if plan else [])+names+(["Cursor"] if review else [])
            for n in used:
                executable(n)
            command=check.get().strip()
            args=[] if ask else (json.loads(command) if command.startswith("[") else command.split())
            if not ask and (not isinstance(args,list) or not args or not all(isinstance(a,str) for a in args) or not args[0]):
                raise ValueError("Enter a test command.")
            brief=("\n".join(history)[-3500:]+"\nCurrent request: "+text) if history else text
            if not messagebox.askokcancel(mode.get()+" with "+", ".join(used),
                (project.get() or "General chat · no project")+"\n\n"+("Read-only question" if ask else "Test: "+json.dumps(args))+
                "\n\nSelected providers can receive project code and recent chat context. "
                "CLI usage may cost money. Only run trusted projects and commands."):
                return
            if project.get():
                saved["projects"]=([project.get()]+[p for p in saved.get("projects",[]) if p!=project.get()])[:3]
            saved.update(project=project.get(),check=command,primary=names[0],model=model.get(),effort=effort.get())
            prefs.write_text(json.dumps(saved),encoding="utf8")
            active=Mission(project.get(),brief,names,args,events.put,planner=plan,cursor=review,chat=ask)
            active.current_prompt=text
            active.model=model.get().strip()
            active.effort=effort.get()
            active.plan_only=mode.get()=="Plan"
            picker.configure(state="disabled")
            if review:
                cursor.set(False)
            busy=True
            send.configure(state="disabled")
            state.configure(text="Working   ·   "+" → ".join(used))
            append("YOU",text)
            prompt.delete("1.0","end")
            def work():
                try:
                    verified={}
                    for name in used:
                        active.guard()
                        ok,detail=status(name)
                        if not ok:
                            events.put(("connect",name,detail,text))
                            return
                        if name in names and len(names)>1:
                            email=identity(name)
                            same=duplicate(name,email,verified)
                            if not email or same:
                                reason="Same account as "+same if same else "Cannot verify email. Select one Codex profile."
                                events.put(("connect",name,reason,text))
                                return
                            verified[name]=email
                    active.run()
                    events.put(("finish",text))
                except WorkspaceCreditsError as e:
                    events.put(("credits",str(e),e.profile,text))
                except Exception as e:
                    events.put(("error",str(e)))
            threading.Thread(target=work,daemon=True).start()
        except Exception as e:
            messagebox.showerror("Overmind",str(e))
    send=btn(actions,"Send  ↑",launch,True,"right")
    btn(actions,"Stop",lambda:active and active.stop.set(),side="right")
    prompt.bind("<Return>",lambda e:(launch(),"break")[1] if not e.state&1 else None)
    poll_timer=None
    def poll():
        nonlocal poll_timer
        nonlocal busy,signing
        while not events.empty():
            item=events.get()
            if isinstance(item,str):
                if not item.startswith("BASE  /"):
                    append("OVERMIND",item)
            elif item[0]=="verifying":
                if panel and panel.winfo_exists():
                    account_labels[item[1]].configure(text="Verifying…")
            elif item[0]=="login":
                _,n,error=item
                signing=None
                accounts()
                inspect(n)
                notice.set(n+" · "+error if error else "")
            elif item[0]=="status":
                _,n,ok,info,email=item
                checking.discard(n)
                summaries[n]=(ok,info)
                identities[n]=email
                repaint()
            elif item[0]=="connect":
                busy=False
                send.configure(state="normal")
                picker.configure(state="normal")
                prompt.insert("1.0",item[3]+"\n" if prompt.get("1.0","end").strip() else item[3])
                state.configure(text=item[1]+" · check account selection")
                append("NOTICE",item[1]+" · "+item[2]+" · Check the account selection, then resend.")
                accounts()
            elif item[0]=="credits":
                busy=False
                send.configure(state="normal")
                picker.configure(state="normal")
                state.configure(text=item[2]+" · Request paused   /   Draft retained")
                append("NOTICE",item[1])
                if not prompt.get("1.0","end").strip():
                    prompt.insert("1.0",item[3])
                prompt.focus_set()
            elif item[0] in ("finish","error"):
                busy=False
                send.configure(state="normal")
                picker.configure(state="normal")
                if item[0]=="finish":
                    active.passed=True
                    history.append("User: "+item[1]+"\nResponse: "+active.answer[-1800:])
                    del history[:-3]
                    state.configure(text="Ready" if active.chat else "Tests passed  ·  Click Review to inspect changes")
                else:
                    state.configure(text="Stopped  ·  Check the activity above")
                    append("NOTICE",item[1])
            else:
                messagebox.showinfo(*item)
        if w.winfo_exists():
            poll_timer=w.after(180,poll)
    def close():
        if busy:
            active.stop.set()
            w.after(350,close)
        else:
            w.destroy()
    w.protocol("WM_DELETE_WINDOW",close)
    reset()
    prompt.focus_set()
    def cancel_poll(event):
        if event.widget is w and poll_timer is not None:
            w.after_cancel(poll_timer)
            threads.db.close()
    w.bind("<Destroy>",cancel_poll,add="+")
    poll()
    w.mainloop()

if __name__=="__main__":
    main()

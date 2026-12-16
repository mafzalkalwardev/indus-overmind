"""Lightweight native desktop client."""
import json, os, queue, threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from accounts import WorkspaceCreditsError, clean_email, recoverable, finish_login, NUMBERED, identity, duplicate, candidate
from engine import Mission
from accounts import HOME, FLEET, INSTALL, executable, login, status

BG,RAIL,PANEL,FG,DIM,MINT="#191b20","#101216","#282c33","#f1f3f7","#adb5c2","#71e4c2"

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
    w.geometry("1030x690")
    w.minsize(790,565)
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
        if busy:
            return False
        history.clear()
        feed.configure(state="normal")
        feed.delete("1.0","end")
        feed.configure(state="disabled")
        prompt.delete("1.0","end")
        show("OVERMIND","What would you like to work on?\n\nOpen Accounts to connect Codex. Ask a question here, or open a project and choose Build.")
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
            for key,var in selected.items():
                var.set(key==n)
            saved["primary"]=n
            prefs.write_text(json.dumps(saved),encoding="utf8")
            state.configure(text=n+" selected · Ask or Build")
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
    rail=tk.Frame(w,bg=RAIL,padx=15,pady=16)
    rail.pack(side="left",fill="y")
    label(rail,"◉   INDUS",10,MINT)
    label(rail,"OVERMIND",17,FG)
    bar=row(rail,pady=9)
    btn(bar,"＋ New chat",reset)
    btn(bar,"Accounts",accounts)
    label(rail,"CODEX   /   IN ORDER",9)
    for n,v in selected.items():
        toggle(rail,n,v)
    label(rail,"PLANNING ONLY",9)
    for n in ("Off","Claude Pro","Claude Ultra"):
        toggle(rail,n,planner,True)
    label(rail,"OPTIONAL REVIEW",9)
    toggle(rail,"Cursor · next build",cursor)
    def archive():
        from cloud_ui import window
        window(w,next((n for n,v in selected.items() if v.get()),"Codex 1"),HOME)
    btn(row(rail,pady=5),"Cloud & history",archive)

    body=tk.Frame(w,bg=BG,padx=20,pady=14)
    body.pack(fill="both",expand=True)
    top=row(body)
    btn(top,"Open project",choose)
    btn(top,"Clear",lambda:reset() and project.set(""))
    tk.Entry(top,textvariable=project,state="readonly",readonlybackground=BG,bd=0,
             fg=DIM).pack(side="left",fill="x",expand=True,padx=7)
    btn(top,"Open run",lambda:active and active.folder.exists() and os.startfile(active.folder),side="right")
    state=label(body,"Ready  ·  One agent at a time",9,MINT)
    composer=row(body,PANEL,side="bottom",pady=5)
    actions=row(composer,side="bottom",padx=8,pady=8)
    testbar=tk.Frame(composer,bg=PANEL)
    tk.Label(testbar,text="Test",bg=PANEL,fg=DIM).pack(side="left")
    tk.Entry(testbar,textvariable=check,bg=BG,fg=FG,insertbackground=MINT,
             relief="flat").pack(side="left",expand=True,fill="x",ipady=4,padx=8)
    prompt=tk.Text(composer,height=3,width=30,bg=PANEL,fg=FG,insertbackground=MINT,
                   padx=13,pady=10,bd=0,wrap="word",font=("Segoe UI",11))
    prompt.pack(fill="x")
    feed=tk.Text(body,bg=BG,fg=FG,wrap="word",height=6,width=30,bd=0,
                 padx=8,pady=12,spacing2=4,font=("Segoe UI",11),state="disabled")
    feed.pack(fill="both",expand=True)
    for name,color in (("YOU",DIM),("OVERMIND",MINT)):
        feed.tag_configure(name,foreground=color,font=("Segoe UI",9,"bold"))
    def show(who,msg):
        feed.configure(state="normal")
        feed.insert("end",who+"\n",who)
        feed.insert("end",msg+"\n\n")
        if int(feed.index("end").split(".")[0])>650:
            feed.delete("1.0","end-600lines")
        feed.configure(state="disabled")
        feed.see("end")
    def change():
        if mode.get()=="Build":
            testbar.pack(fill="x",padx=10)
        else:
            testbar.pack_forget()
    for n in ("Ask","Build"):
        tk.Radiobutton(actions,text=n,value=n,variable=mode,command=change,bg=PANEL,
            fg=FG,selectcolor=BG,activebackground=PANEL,activeforeground=MINT).pack(side="left")
    def launch():
        nonlocal active,busy
        if busy:
            return
        try:
            ask=mode.get()=="Ask"
            names=[n for n,v in selected.items() if v.get()]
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
            saved.update(project=project.get(),check=command,primary=names[0])
            prefs.write_text(json.dumps(saved),encoding="utf8")
            active=Mission(project.get(),brief,names,args,events.put,planner=plan,cursor=review,chat=ask)
            active.current_prompt=text
            if review:
                cursor.set(False)
            busy=True
            send.configure(state="disabled")
            state.configure(text="Working   ·   "+" → ".join(used))
            show("YOU",text)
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
                    show("OVERMIND",item)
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
                prompt.insert("1.0",item[3]+"\n" if prompt.get("1.0","end").strip() else item[3])
                state.configure(text=item[1]+" · check account selection")
                show("OVERMIND",item[1]+" · "+item[2]+" · Check the account selection, then resend.")
                accounts()
            elif item[0]=="credits":
                busy=False
                send.configure(state="normal")
                state.configure(text=item[2]+" · Workspace out of credits")
                show("OVERMIND",item[1])
                if not prompt.get("1.0","end").strip():
                    prompt.insert("1.0",item[3])
                prompt.focus_set()
            elif item[0] in ("finish","error"):
                busy=False
                send.configure(state="normal")
                if item[0]=="finish":
                    history.append("User: "+item[1]+"\nResponse: "+active.answer[-1800:])
                    del history[:-3]
                    state.configure(text="Ready" if active.chat else "Tests passed  ·  Open run to review the patch")
                else:
                    state.configure(text="Stopped  ·  Check the activity above")
                    show("OVERMIND",item[1])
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
    w.bind("<Destroy>",cancel_poll,add="+")
    poll()
    w.mainloop()

if __name__=="__main__":
    main()

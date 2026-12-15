import tkinter as tk
from tkinter import filedialog, messagebox
import json, os, queue, threading
from engine import HOME, Mission, FLEET, executable, login

BG, CARD, INK, MUTE, GREEN="#0a111c","#131f30","#edf6fc","#9db0c8","#59e6c6"
def main():
    HOME.mkdir(exist_ok=True,parents=True)
    (HOME/"runs").mkdir(exist_ok=True)
    w=tk.Tk()
    w.title("INDUS OVERMIND    /    Mission control")
    w.geometry("1090x755")
    w.minsize(930,680)
    w.configure(bg=BG)
    w.option_add("*Font","{Segoe UI} 10")
    def label(parent,text,size=10,color=MUTE):
        tk.Label(parent,text=text,font=("Segoe UI",size,"bold"),bg=parent["bg"],
                 fg=color).pack(anchor="w",pady=4)
    def button(parent,text,fn,side="left",accent=False):
        b=tk.Button(parent,text=text,command=fn,relief="flat",bd=0,cursor="hand2",
                    bg=GREEN if accent else "#23364e",fg=BG if accent else INK,
                    padx=12,pady=6,activebackground=GREEN)
        b.pack(side=side,padx=3)
        return b
    def row(parent):
        f=tk.Frame(parent,bg=parent["bg"])
        f.pack(fill="x",pady=4)
        return f
    def field(parent):
        e=tk.Entry(parent,bg=CARD,fg=INK,insertbackground=GREEN,bd=0)
        e.pack(side="left",fill="x",expand=True,ipady=8)
        return e
    rail=tk.Frame(w,bg=CARD,padx=18,pady=20)
    rail.pack(side="left",fill="y")
    label(rail,"◉   I N D U S",12,GREEN)
    label(rail,"OVERMIND",21,INK)
    label(rail,"Many minds. One mission.")
    label(rail,"\n01    /    SELECT AGENTS",10,GREEN)
    selected={}
    def connect(name):
        try:
            login(name)
        except Exception as e:
            messagebox.showerror("Login",str(e))
    for name in FLEET:
        bar=row(rail)
        var=selected[name]=tk.BooleanVar()
        try:
            executable(name)
            available=True
        except RuntimeError:
            available=False
        tk.Checkbutton(bar,text=name,variable=var,selectcolor=BG,fg=INK,bg=CARD,
          activebackground=CARD,activeforeground=GREEN,state="normal" if available else "disabled"
          ).pack(side="left")
        if available:
            button(bar,"Sign in",lambda n=name:connect(n),"right")
        else:
            label(bar,"CLI missing",9)
    label(rail,"\nFirst selected agent plans.\nLast agent reviews.\nRestart after installing CLIs.",9)
    button(row(rail),"Mission history",lambda:os.startfile(HOME/"runs"))
    body=tk.Frame(w,bg=BG,padx=24,pady=18)
    body.pack(fill="both",expand=True)
    label(body,"Mission control",22,INK)
    label(body,"02    /    GIT PROJECT",10,GREEN)
    bar=row(body)
    project=field(bar)
    def fill(e,s):
        e.delete(0,"end")
        e.insert(0,s)
    def browse():
        p=filedialog.askdirectory()
        if p:
            fill(project,p)
    button(bar,"Browse",browse)
    label(body,"03    /    OBJECTIVE",10,GREEN)
    goal=tk.Text(body,height=5,bg=CARD,fg=INK,insertbackground=GREEN,wrap="word",
                 padx=12,pady=10,bd=0,width=50)
    goal.pack(fill="x")
    label(body,"Test command as a JSON list   ·   Runs in the candidate clone")
    check=field(row(body))
    fill(check,'["python", "-m", "unittest", "discover", "-v"]')
    controls=row(body)
    events=queue.Queue()
    active=None
    def restore():
        path=filedialog.askopenfilename(initialdir=HOME/"runs",filetypes=[("Mission","mission.json")])
        if path:
            try:
                with open(path,encoding="utf8") as f:
                    data=json.load(f)
                fill(project,data["root"])
                fill(check,json.dumps(data["check"]))
                goal.delete("1.0","end")
                goal.insert("1.0",data["goal"])
            except Exception as e:
                messagebox.showerror("Restore",str(e))
    def launch():
        nonlocal active
        try:
            args=json.loads(check.get())
            names=[n for n,v in selected.items() if v.get()]
            text=goal.get("1.0","end").strip()
            if not names or not project.get() or not text:
                raise ValueError("Choose agents, project and objective.")
            if not isinstance(args,list) or not args or not all(isinstance(x,str) for x in args) or not args[0]:
                raise ValueError("Provide a JSON list of command arguments.")
            for n in names:
                executable(n)
            if not messagebox.askokcancel("Authorize mission",
                "Selected providers may receive code and peer reports. CLI usage may incur fees. "
                "Agents and tests can run local code. Use a trusted repository in an isolated environment.\n\n"+
                ", ".join(names)+"\n"+project.get()+"\n"+json.dumps(args)):
                return
            active=Mission(project.get(),text,names,args,events.put)
            run.config(state="disabled")
            feed.delete("1.0","end")
            def work():
                try:
                    active.run()
                except Exception as e:
                    events.put("Ended: "+str(e))
                finally:
                    events.put(None)
            threading.Thread(target=work,daemon=True).start()
        except Exception as e:
            messagebox.showerror("Mission",str(e))
    run=button(controls,"Launch mission",launch,accent=True)
    button(controls,"Stop",lambda:active and active.stop.set())
    button(controls,"Load brief",restore)
    button(controls,"Open run",lambda:active and os.startfile(active.folder))
    label(body,"04    /    ACTIVITY",10,GREEN)
    feed=tk.Text(body,bg=CARD,fg=INK,wrap="word",font=("Consolas",10),
                 bd=0,padx=12,pady=10,width=50,height=8)
    feed.pack(fill="both",expand=True)
    feed.insert("end","Ready. Sign in through each installed CLI, then select your team.\n")
    def poll():
        while not events.empty():
            msg=events.get()
            if msg is None:
                run.config(state="normal")
            else:
                feed.insert("end",msg+"\n\n")
                feed.see("end")
        w.after(120,poll)
    def close():
        if str(run["state"])=="disabled":
            active.stop.set()
            w.after(350,close)
        else:
            w.destroy()
    w.protocol("WM_DELETE_WINDOW",close)
    poll()
    w.mainloop()

if __name__=="__main__":
    main()

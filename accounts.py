"""Provider CLI adapters. Passwords, links and device codes stay in provider UI."""
import os
import json
import threading
import time
import uuid
from pathlib import Path
import re
import shutil
import subprocess as sp

HOME = Path(os.getenv("LOCALAPPDATA", Path.home())) / "IndusOvermind"
LOCAL = "Codex local"
FLEET = {LOCAL:"codex", **{f"Codex {i}":"codex" for i in range(1,5)},
         "Claude Pro":"claude", "Claude Ultra":"claude", "Cursor":"agent"}
WIN = os.name == "nt"
NO_WINDOW = sp.CREATE_NO_WINDOW if WIN else 0
INSTALL = {
    "codex":"Install Node.js and run npm install -g @openai/codex in CMD. Then restart OVERMIND.",
    "claude":"Install Claude Code for Windows, then restart OVERMIND. See https://code.claude.com/docs/en/setup",
    "agent":"Install a compatible Cursor CLI providing cursor-agent or agent on Windows. The editor alone is insufficient."
}

NUMBERED=tuple(n for n in FLEET if FLEET[n]=="codex" and n!=LOCAL)
_probe_lock=threading.Lock()

def profile_dir(name):
    root=HOME/"profiles"
    default=root/name.replace(" ","")
    if name in NUMBERED:
        pointer=root/(default.name+".active")
        if pointer.exists():
            token=pointer.read_text(encoding="ascii").strip()
            if not re.fullmatch("[a-f0-9]{32}",token):
                raise ValueError("Invalid slot mapping for "+name)
            return root/(default.name+"-"+token)
    return default

def candidate(name):
    if name not in NUMBERED:
        raise ValueError("Only numbered Codex slots can be replaced")
    return HOME/"profiles"/(name.replace(" ","")+"-"+uuid.uuid4().hex)

def activate(name,folder,expected,actual,others):
    if name not in NUMBERED or not actual or expected.strip().casefold()!=actual.casefold():
        raise ValueError("Email mismatch or unavailable. Original slot unchanged.")
    for other,email in others.items():
        if other in NUMBERED and other!=name and email and email.casefold()==actual.casefold():
            raise ValueError("Already connected as "+other+". Original slot unchanged.")
    root=HOME/"profiles"
    prefix=name.replace(" ","")
    if folder.parent!=root or not folder.is_dir() or not re.fullmatch(prefix+"-[a-f0-9]{32}",folder.name):
        raise ValueError("Invalid candidate directory")
    tmp=root/(folder.name+".tmp")
    tmp.write_text(folder.name[-32:],encoding="ascii")
    tmp.replace(root/(prefix+".active"))

def environment(name="",override=None):
    env = {k:v for k,v in os.environ.items() if not k.upper().endswith(
        ("_API_KEY","_AUTH_TOKEN","_ACCESS_TOKEN")) and k.upper() not in
        ("GH_TOKEN","GITHUB_TOKEN","CODEX_HOME","CLAUDE_CONFIG_DIR","CLAUDECODE",
         "CLAUDE_CODE_OAUTH_TOKEN","CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR")}
    env.update(GIT_TERMINAL_PROMPT="0", PYTHONUTF8="1")
    if name==LOCAL:
        if os.environ.get("CODEX_HOME"):
            env["CODEX_HOME"]=os.environ["CODEX_HOME"]
    elif name and name!="Cursor":
        if name not in FLEET:
            raise ValueError("Unknown profile")
        folder=override or profile_dir(name)
        folder.mkdir(parents=True,exist_ok=True)
        if name.startswith("Codex"):
            env["CODEX_HOME"]=str(folder)
            config=folder/"config.toml"
            if not config.exists():
                config.write_text('cli_auth_credentials_store = "file"\n',encoding="utf8")
        else:
            env["CLAUDE_CONFIG_DIR"]=str(folder)
    return env

def executable(name):
    tool=FLEET[name]
    dirs=[]
    if WIN:
        dirs=[Path.home()/".local"/"bin",Path.home()/".cursor"/"bin"]
        if os.getenv("APPDATA"):
            dirs.append(Path(os.environ["APPDATA"])/"npm")
    for cmd in (["cursor-agent","agent"] if tool=="agent" else [tool]):
        for suffix in ([".exe",".cmd",".bat"] if WIN else [""]):
            path=shutil.which(cmd+suffix)
            if path:
                return str(Path(path).resolve())
            for folder in dirs:
                candidate=folder/(cmd+suffix)
                if candidate.is_file():
                    return str(candidate)
    raise RuntimeError(name+" CLI missing. "+INSTALL[tool])

def command(name,*args):
    path=Path(executable(name))
    # Invoke the npm package with Node directly where possible. Windows
    # extensionless npm shim scripts are shell scripts, not Win32 executables.
    if WIN and path.suffix.lower()==".cmd" and FLEET[name]=="codex":
        script=path.parent/"node_modules"/"@openai"/"codex"/"bin"/"codex.js"
        node=shutil.which("node.exe")
        if node and script.is_file():
            return [node,str(script),*args]
    return [str(path),*args]

def login(name,device=False,override=None):
    HOME.mkdir(parents=True,exist_ok=True)
    if device and FLEET[name]!="codex":
        raise ValueError("Device sign-in is available for Codex only")
    args=["auth","login"] if FLEET[name]=="claude" else ["login"]
    if device:
        args.append("--device-auth")
    # Let the official interactive CLI render its own browser URL or code.
    # The parent watches only the exit status, never the login transcript.
    return sp.Popen(command(name,*args),env=environment(name,override),cwd=HOME,
                    creationflags=sp.CREATE_NEW_CONSOLE if WIN else 0)

def status(name,override=None):
    HOME.mkdir(parents=True,exist_ok=True)
    tool=FLEET[name]
    args={"codex":["login","status"],"claude":["auth","status","--text"],"agent":["status"]}
    try:
        r=sp.run(command(name,*args[tool]),cwd=HOME,env=environment(name,override),
                 capture_output=True,timeout=20,encoding="utf8",errors="replace",
                 creationflags=NO_WINDOW,stdin=sp.DEVNULL)
    except sp.TimeoutExpired:
        return False,"Check timed out. Retry when online."
    text=re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]","",r.stdout+"\n"+r.stderr).lower()
    if "api key" in text or "api_key" in text:
        return False,"API key detected. Use subscription sign-in."
    if any(x in text for x in ("not logged in","not authenticated","signed out","not signed in")):
        return False,"Signed out"
    if r.returncode:
        return False,"Check failed (exit %s). Sign in or update the CLI."%r.returncode
    if tool=="codex" and "logged in" not in text:
        return False,"Unrecognized login status. Update Codex."
    if tool=="agent" and not any(x in text for x in ("logged in","authenticated","login successful","signed in")):
        return False,"Unable to verify Cursor session."
    return True,"Signed in"+(" · ChatGPT" if "chatgpt" in text else "")

def identity(name,override=None):
    """Read only the display email via the official CLI. No credential files are read."""
    try:
        with _probe_lock:
            env=environment(name,override)
            if FLEET[name]=="claude":
                r=sp.run(command(name,"auth","status"),env=env,cwd=HOME,timeout=12,
                    capture_output=True,stdin=sp.DEVNULL,creationflags=NO_WINDOW)
                return clean_email(json.loads(r.stdout).get("email")) if not r.returncode else ""
            if FLEET[name]!="codex":
                return ""
            with sp.Popen(command(name,"app-server"),env=env,cwd=HOME,stdin=sp.PIPE,
                          stdout=sp.PIPE,stderr=sp.DEVNULL,creationflags=NO_WINDOW) as p:
                def terminate():
                    if p.poll() is None:
                        if WIN:
                            try:
                                sp.run(["taskkill","/PID",str(p.pid),"/T","/F"],
                                       capture_output=True,creationflags=NO_WINDOW,timeout=4)
                            except (OSError,sp.TimeoutExpired):
                                pass
                        if p.poll() is None:
                            p.kill()
                timer=threading.Timer(20,terminate)
                timer.daemon=True
                timer.start()
                try:
                    def rpc(data):
                        p.stdin.write(json.dumps(data).encode()+b"\n")
                        p.stdin.flush()
                        if "id" in data:
                            for line in p.stdout:
                                try:
                                    msg=json.loads(line)
                                except ValueError:
                                    continue
                                if not isinstance(msg,dict):
                                    continue
                                if msg.get("id")==data["id"] and "method" not in msg:
                                    return msg.get("result") or {}
                            raise RuntimeError("No response")
                    rpc({"id":1,"method":"initialize","params":{"clientInfo":{
                         "name":"indus_overmind","title":"OVERMIND","version":"1.0"},"capabilities":None}})
                    rpc({"method":"initialized"})
                    result=rpc({"id":2,"method":"account/read","params":{"refreshToken":False}})
                    return clean_email((result.get("account") or {}).get("email"))
                finally:
                    try:
                        p.stdin.close()
                        p.wait(timeout=2)
                    except (OSError,sp.TimeoutExpired):
                        terminate()
                    finally:
                        timer.cancel()
    except (OSError,ValueError,RuntimeError,sp.SubprocessError,AttributeError):
        return ""

def clean_email(value):
    if isinstance(value,str) and re.fullmatch(r"[^@\s]+@[^@\s]+",value.strip()):
        return value.strip()
    return ""

def duplicate(name,email,others):
    if not email:
        return ""
    return next((n for n in FLEET if n!=name and FLEET[n]==FLEET[name] and
                 (others.get(n) or "").casefold()==email.casefold()),"")

def scan_numbered(exclude):
    result={}
    for n in NUMBERED:
        if n==exclude:
            continue
        ok,msg=status(n)
        if not ok and msg=="Signed out":
            continue
        email=identity(n) if ok else ""
        if not email:
            raise ValueError("Cannot verify "+n+". Check that profile first. Original slot unchanged.")
        result[n]=email
    return result

def recoverable(name):
    """Only consider the latest inactive attempt for this slot. Never inspect credentials."""
    if name not in NUMBERED:
        return None
    prefix=name.replace(" ","")
    root=HOME/"profiles"
    active=profile_dir(name)
    marker=root/(prefix+".active")
    since=marker.stat().st_mtime_ns if marker.exists() else 0
    options=[d for d in root.glob(prefix+"-*")
             if re.fullmatch(prefix+"-[a-f0-9]{32}",d.name)
             and d!=active and d.is_dir() and not d.is_symlink()
             and not getattr(d,"is_junction",lambda:False)()
             and d.stat().st_mtime_ns>=since]
    return max(options,key=lambda d:d.stat().st_mtime_ns,default=None)

def finish_login(name,folder,expected):
    if not clean_email(expected) or name not in NUMBERED:
        raise ValueError("Enter the exact ChatGPT sign-in email.")
    if folder is None or not folder.is_dir():
        raise ValueError("No saved attempt found. Choose Device code for this slot.")
    detail="Email unavailable"
    for delay in (0,1,3):
        if delay:
            time.sleep(delay)
        ok,detail=status(name,folder)
        if not ok:
            continue
        actual=identity(name,folder)
        if not actual:
            detail="Signed in, but Codex did not report an email"
            continue
        if actual.casefold()!=expected.strip().casefold():
            raise ValueError("Wrong account. Original slot unchanged. Use Device code in the intended browser profile.")
        activate(name,folder,expected,actual,scan_numbered(name))
        return
    if detail=="Signed out":
        raise ValueError("This attempt is signed out. Original slot unchanged. Choose Device code to sign in again.")
    raise ValueError(detail+". Original slot unchanged. Retry Recover or update the Codex CLI.")

def console():
    print("INDUS OVERMIND | Connect a subscription")
    names=list(FLEET)
    while True:
        for i,n in enumerate(names,1):
            print(f"{i}. {n}")
        choice=input("Choose a number or press Enter to exit: ").strip()
        if not choice:
            return
        if choice not in map(str,range(1,len(names)+1)):
            continue
        name=names[int(choice)-1]
        try:
            print(name,executable(name))
            ok,detail=status(name)
            print(detail,identity(name) if ok else "")
            action=input("B = browser, D = device login, R = recover numbered slot, Enter = back: ").lower().strip()
            if action=="r" and name in NUMBERED:
                finish_login(name,recoverable(name),input("Exact intended email: "))
                print("Verified and connected",name)
                continue
            if action not in ("b","d"):
                continue
            if action=="d" and FLEET[name]!="codex":
                print("Choose B for this provider.")
                continue
            args=["auth","login"] if FLEET[name]=="claude" else ["login"]
            if action=="d":
                args.append("--device-auth")
            folder=None
            if name in NUMBERED:
                expected=input("Exact ChatGPT email intended for "+name+": ").strip()
                if not clean_email(expected):
                    print("No valid email. Original slot unchanged.")
                    continue
                folder=candidate(name)
            sp.run(command(name,*args),cwd=HOME,env=environment(name,folder),check=True)
            if folder:
                finish_login(name,folder,expected)
            print(name,status(name)[1])
        except Exception as exc:
            print(exc)


class WorkspaceCreditsError(RuntimeError):
    def __init__(self,name):
        self.profile=name
        super().__init__(name+" · Workspace out of credits. Check this workspace’s allowance "
                         "with its owner, or select another authorized workspace in Accounts → Use.")

class UsageLimitError(WorkspaceCreditsError):
    def __init__(self,name):
        self.profile=name
        RuntimeError.__init__(self,name+" · Usage limit reached. Your draft is saved. Check your provider allowance before retrying.")

def provider_error(name,code,out,err):
    """Only expose known failure categories. CLI transcripts may contain user data."""
    raw=(err or out).casefold()
    if "workspace is out of credits" in raw or "workspace out of credits" in raw:
        return WorkspaceCreditsError(name)
    if any(s in raw for s in ("usage limit","rate limit","usage_limit","rate_limit")):
        return UsageLimitError(name)
    if "not logged in" in raw or "unauthorized" in raw or "authentication required" in raw:
        return RuntimeError(name+" · Sign-in required. Open Accounts and check this profile.")
    if "connection refused" in raw or "timed out" in raw:
        return RuntimeError(name+" · Connection failed. Check your network and retry.")
    if code==0:
        return RuntimeError(name+" · No reply returned by the CLI.")
    return RuntimeError(f"{name} · CLI failed (exit {code}). Check CLI version and provider status.")

if __name__=="__main__":
    console()

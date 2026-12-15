"""Provider CLI adapters. Passwords, links and device codes stay in provider UI."""
import os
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

def environment(name=""):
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
        folder=HOME/"profiles"/name.replace(" ","")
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

def login(name,device=False):
    HOME.mkdir(parents=True,exist_ok=True)
    if device and FLEET[name]!="codex":
        raise ValueError("Device sign-in is available for Codex only")
    args=["auth","login"] if FLEET[name]=="claude" else ["login"]
    if device:
        args.append("--device-auth")
    # Let the official interactive CLI render its own browser URL or code.
    # The parent watches only the exit status, never the login transcript.
    return sp.Popen(command(name,*args),env=environment(name),cwd=HOME,
                    creationflags=sp.CREATE_NEW_CONSOLE if WIN else 0)

def status(name):
    HOME.mkdir(parents=True,exist_ok=True)
    tool=FLEET[name]
    args={"codex":["login","status"],"claude":["auth","status","--text"],"agent":["status"]}
    try:
        r=sp.run(command(name,*args[tool]),cwd=HOME,env=environment(name),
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
            print(status(name)[1])
            action=input("B = browser login, D = Codex device login, Enter = back: ").lower().strip()
            if action not in ("b","d"):
                continue
            if action=="d" and FLEET[name]!="codex":
                print("Choose B for this provider.")
                continue
            args=["auth","login"] if FLEET[name]=="claude" else ["login"]
            if action=="d":
                args.append("--device-auth")
            sp.run(command(name,*args),cwd=HOME,env=environment(name))
            print(name,status(name)[1])
        except Exception as exc:
            print(exc)

if __name__=="__main__":
    console()

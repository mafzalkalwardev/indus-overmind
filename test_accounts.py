import os, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, Mock
import accounts as a
from engine import Mission

class Accounts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.enterContext(patch.object(a,"HOME",self.home))

    def test_profiles(self):
        homes=[a.environment(f"Codex {i}")["CODEX_HOME"] for i in range(1,5)]
        self.assertEqual(len(set(homes)),4)
        for home in homes:
            self.assertIn('"file"',(Path(home)/"config.toml").read_text())
        self.assertNotEqual(a.environment("Claude Pro")["CLAUDE_CONFIG_DIR"],
                            a.environment("Claude Ultra")["CLAUDE_CONFIG_DIR"])

    def test_existing_login_no_copy(self):
        with patch.dict(os.environ,CODEX_HOME="example",OPENAI_API_KEY="fake",CLAUDE_CODE_OAUTH_TOKEN="fake"):
            env=a.environment(a.LOCAL)
            self.assertEqual(env["CODEX_HOME"],"example")
            self.assertNotIn("OPENAI_API_KEY",env)
            self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN",env)
            self.assertNotEqual(a.environment("Codex 1")["CODEX_HOME"],"example")
            self.assertFalse((self.home/"profiles"/"Codex1"/"auth.json").exists())

    @patch("accounts.executable",return_value="codex.exe")
    @patch("accounts.sp.run")
    def test_status(self,run,exe):
        for code,output,want in [(0,"Logged in using ChatGPT",True),(1,"Not logged in",False),
                                 (0,"Logged in using an API key - private",False),(0,"",False)]:
            run.return_value=subprocess.CompletedProcess([],code,"",output)
            ok,message=a.status("Codex 1")
            self.assertEqual(ok,want)
            self.assertNotIn("private",message)

    @patch("accounts.executable",return_value="codex.exe")
    @patch("accounts.sp.Popen")
    def test_device_command(self,popen,exe):
        a.login("Codex 3",True)
        self.assertEqual(popen.call_args.args[0],["codex.exe","login","--device-auth"])
        self.assertEqual(Path(popen.call_args.kwargs["env"]["CODEX_HOME"]).name,"Codex3")
        with self.assertRaises(ValueError):
            a.login("Claude Pro",True)

    def test_general_chat(self):
        m=Mission("","hello",["Codex 1"],[],print,self.home,chat=True)
        m.ask=Mock(return_value="ok")
        m.run()
        self.assertEqual(m.ask.call_args.args[1],m.folder)
        self.assertFalse(m.result.exists())

    def test_npm_shim(self):
        script=self.home/"node_modules/@openai/codex/bin/codex.js"
        script.parent.mkdir(parents=True)
        script.touch()
        with patch.object(a,"WIN",True),patch.object(a,"executable",return_value=str(self.home/"codex.cmd")),patch.object(a.shutil,"which",return_value="node.exe"):
            self.assertEqual(a.command("Codex 2","login"),["node.exe",str(script),"login"])

    @unittest.skipUnless(os.name=="nt" or os.getenv("DISPLAY"),"Requires a graphical desktop")
    def test_gui(self):
        import desktop as ui
        root=ui.tk.Tk()
        failures=[]
        def buttons(parent):
            for child in parent.winfo_children():
                if isinstance(child,ui.tk.Button):
                    yield child
                yield from buttons(child)
        def inspect():
            try:
                next(x for x in buttons(root) if x["text"]=="Accounts").invoke()
                root.update_idletasks()
                labels=[x["text"] for x in buttons(root)]
                self.assertEqual(labels.count("Device code"),5)
                self.assertEqual(labels.count("Recover"),4)
                self.assertEqual(labels.count("Sign in"),8)
                next(x for x in buttons(root) if x["text"]=="Use").invoke()
                self.assertEqual(ui.json.loads((self.home/"preferences.json").read_text())["primary"],a.LOCAL)
            except BaseException as e:
                failures.append(e)
            finally:
                root.destroy()
        root.after(100,inspect)
        with patch.object(ui,"HOME",self.home),patch.object(ui.tk,"Tk",return_value=root),patch.object(ui,"executable",return_value="mock"),patch.object(ui,"identity",return_value=""),patch.object(ui,"status",return_value=(True,"Signed in")):
            ui.main()
        if failures:
            raise failures[0]

    @unittest.skipUnless(os.name=="nt","Windows command shim")
    def test_windows_cli_with_spaces(self):
        folder=self.home/"CLI tools"
        folder.mkdir()
        shim=folder/"codex.cmd"
        shim.write_text('@echo off\nif not "%1 %2"=="login status" exit /b 2\n'
                        'if not exist "%CODEX_HOME%\\config.toml" exit /b 3\n'
                        'echo Logged in using ChatGPT 1>&2\nexit /b 0\n')
        with patch.object(a,"executable",return_value=str(shim)):
            self.assertTrue(a.status("Codex 1")[0])

    def test_replace_slot(self):
        original=a.environment("Codex 2")["CODEX_HOME"]
        folder=a.candidate("Codex 2")
        folder.mkdir()
        for actual,others in [("",{}),("wrong@example.com",{}),("new@example.com",{"Codex 1":"NEW@example.com"})]:
            with self.assertRaises(ValueError):
                a.activate("Codex 2",folder,"new@example.com",actual,others)
            self.assertEqual(a.environment("Codex 2")["CODEX_HOME"],original)
        a.activate("Codex 2",folder,"new@example.com","New@example.com",{})
        self.assertEqual(a.environment("Codex 2")["CODEX_HOME"],str(folder))
        self.assertTrue(Path(original).exists())

    def test_duplicate(self):
        self.assertEqual(a.duplicate("Codex 1","a@example.com",{"Codex 2":"A@example.com"}),"Codex 2")
        self.assertFalse(a.duplicate("Codex 1","a@example.com",{"Claude Pro":"a@example.com"}))
        self.assertFalse(a.duplicate("Codex 1","",{}))

    def test_rpc(self):
        import sys
        script="""import json,sys
for line in sys.stdin:
    msg=json.loads(line)
    if 'id' in msg:
        data={'account':{'email':'example@example.com'}} if msg['method']=='account/read' and not msg['params']['refreshToken'] else {}
        print(json.dumps({'id':msg['id'],'result':data}),flush=True)
"""
        with patch.object(a,"command",return_value=[sys.executable,"-c",script]):
            self.assertEqual(a.identity("Codex 1"),"example@example.com")

    @patch("accounts.time.sleep")
    @patch("accounts.scan_numbered",return_value={})
    @patch("accounts.identity",side_effect=["","real@example.com"])
    @patch("accounts.status",return_value=(True,"Signed in"))
    def test_recover_after_missing_email(self,status,identity,scan,sleep):
        name="Codex 3"
        folder=a.candidate(name)
        folder.mkdir(parents=True)
        self.assertIsNone(a.recoverable("Codex 2"))
        a.finish_login(name,a.recoverable(name),"real@example.com")
        self.assertEqual(a.profile_dir(name),folder)
        self.assertIsNone(a.recoverable(name))
        self.assertEqual(identity.call_count,2)
        status.assert_called_with(name,folder)

    @patch("accounts.time.sleep")
    @patch("accounts.status",return_value=(True,"Signed in"))
    def test_retry_keeps_both_profiles(self,status,sleep):
        name="Codex 3"
        old=Path(a.environment(name)["CODEX_HOME"])
        folder=a.candidate(name)
        folder.mkdir()
        for email in ("","different@example.com","real@example.com"):
            with patch.object(a,"identity",return_value=email),patch.object(
                    a,"scan_numbered",return_value={"Codex 2":"real@example.com"}):
                with self.assertRaises(ValueError):
                    a.finish_login(name,folder,"real@example.com")
            self.assertEqual(a.profile_dir(name),old)
            self.assertEqual(a.recoverable(name),folder)

    def test_no_saved_attempt(self):
        with self.assertRaisesRegex(ValueError,"Device code"):
            a.finish_login("Codex 3",None,"real@example.com")

    @unittest.skipUnless(os.name=="nt" or os.getenv("DISPLAY"),"Requires a graphical desktop")
    def test_credit_dialog(self):
        import desktop as ui
        root=ui.tk.Tk()
        failures=[]
        def widgets(parent):
            for child in parent.winfo_children():
                yield child
                yield from widgets(child)
        def check():
            try:
                texts=[x for x in widgets(root) if isinstance(x,ui.tk.Text)]
                prompt=next(x for x in texts if x["state"]=="normal")
                feed=next(x for x in texts if x["state"]=="disabled")
                prompt.insert("1.0","hello")
                next(x for x in widgets(root) if isinstance(x,ui.tk.Button) and x["text"].startswith("Send")).invoke()
                def verify():
                    try:
                        result=feed.get("1.0","end")
                        self.assertEqual(result.count("hello"),1)
                        self.assertEqual(result.count("Workspace out of credits"),1)
                        picker=next(x for x in widgets(root) if isinstance(x,ui.tk.OptionMenu) and x["text"]=="Codex 1")
                        picker["menu"].invoke(1)
                        self.assertEqual(picker["text"],"Codex 2")
                        self.assertEqual(prompt.get("1.0","end-1c"),"hello")
                    except BaseException as e:
                        failures.append(e)
                    finally:
                        root.destroy()
                root.after(900,verify)
            except BaseException as e:
                failures.append(e)
                root.destroy()
        root.after(100,check)
        with patch.object(ui,"HOME",self.home),patch.object(ui.tk,"Tk",return_value=root),patch.object(ui,"executable",return_value="mock"),patch.object(ui,"status",return_value=(True,"Signed in")),patch.object(ui.messagebox,"askokcancel",return_value=True),patch.object(ui.Mission,"run",side_effect=a.WorkspaceCreditsError("Codex 1")):
            ui.main()
        if failures:
            raise failures[0]

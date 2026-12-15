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
                self.assertEqual(labels.count("Sign in"),8)
                next(x for x in buttons(root) if x["text"]=="Use").invoke()
                self.assertEqual(ui.json.loads((self.home/"preferences.json").read_text())["primary"],a.LOCAL)
            except BaseException as e:
                failures.append(e)
            finally:
                root.destroy()
        root.after(100,inspect)
        with patch.object(ui,"HOME",self.home),patch.object(ui.tk,"Tk",return_value=root),patch.object(ui,"executable",return_value="mock"),patch.object(ui,"status",return_value=(True,"Signed in")):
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

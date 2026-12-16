import json, sys, tempfile, unittest
from pathlib import Path
from engine import Mission, git

class Fake(Mission):
    conflict=False
    def ask(self,name,path,instruction,edit=False):
        if instruction.startswith("Plan"):
            return json.dumps({n:"write "+n for n in self.team})
        if instruction.startswith("Review"):
            assert "done" in instruction
            return "PASS"
        if instruction.startswith("Fix"):
            (path/"fixed").write_text("ok")
        else:
            (path/("same" if self.conflict else name)).write_text(name)
        return "done"

class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.root=self.base/"source"
        self.root.mkdir()
        git(self.root,"init")
        (self.root/"hello").write_text("hello")
        git(self.root,"add",".")
        git(self.root,"commit","-m","start")
        self.m=Fake(self.root,"demo",["Codex 1","Codex 2"],[sys.executable,"-c",
            "from pathlib import Path; assert Path('Codex 1').exists() and Path('Codex 2').exists()"],print,self.base)

    def test_sequential(self):
        self.m.run()
        self.assertFalse((self.root/"Codex 1").exists())
        git(self.root,"apply","--check",str(self.m.folder/"review.patch"))

    def test_repair(self):
        self.m.check[-1]+="; assert Path('fixed').exists()"
        self.m.run()
        self.assertIn("fixed",(self.m.folder/"review.patch").read_text())

    def test_failure(self):
        self.m.check[-1]="exit(1)"
        with self.assertRaisesRegex(RuntimeError,"after one repair"):
            self.m.run()
        self.assertFalse((self.m.folder/"review.patch").exists())

    def test_forbidden_worker(self):
        self.m.team=["Claude Pro"]
        with self.assertRaises(ValueError):
            self.m.run()
        self.assertFalse(self.m.result.exists())

    def test_dirty(self):
        (self.root/"hello").write_text("user")
        with self.assertRaises(ValueError):
            self.m.run()
        self.assertEqual((self.root/"hello").read_text(),"user")

    def test_cancel(self):
        self.m.stop.set()
        with self.assertRaisesRegex(RuntimeError,"Cancelled"):
            self.m.process(self.m.check,self.root)

    def test_routing_and_cleanup(self):
        calls=[]
        ask=self.m.ask
        def record(n,path,task,edit=False):
            calls.append((n,edit))
            return ask(n,path,task,edit)
        self.m.ask=record
        self.m.planner="Claude Ultra"
        self.m.cursor=True
        self.m.run()
        self.assertEqual(calls,[("Claude Ultra",False),("Codex 1",True),
                                ("Codex 2",True),("Cursor",False)])
        self.assertFalse(self.m.result.exists())
        self.assertTrue((self.m.folder/"review.patch").is_file())

    def test_ask_no_clone(self):
        from unittest.mock import Mock
        self.m.chat=True
        self.m.planner="Claude Pro"
        self.m.cursor=True
        self.m.ask=Mock(return_value="reply")
        self.m.run()
        self.m.ask.assert_called_once()
        self.assertEqual(self.m.ask.call_args.args[:2],("Codex 1",self.root.resolve()))
        self.assertFalse(self.m.result.exists())

    def test_single_codex(self):
        from unittest.mock import Mock
        self.m.team=["Codex 1"]
        self.m.check[-1]="assert True"
        self.m.ask=Mock(return_value="done")
        self.m.run()
        self.m.ask.assert_called_once()
        self.assertEqual(self.m.ask.call_args.args[0],"Codex 1")

    def test_output_bound(self):
        code,out,err=self.m.process([sys.executable,"-c",
            "import sys;print('x'*1000000);print(sys.stdin.read(),file=sys.stderr)"],self.root,prompt="ok")
        self.assertEqual((code,len(out),err.strip()),(0,65536,"ok"))

    def test_role_guards(self):
        for n in ("Claude Pro","Claude Ultra","Cursor"):
            with self.assertRaises(ValueError):
                Mission.ask(self.m,n,self.root,"Implement",True)

    def test_credit_error_is_private_and_not_retried(self):
        from accounts import WorkspaceCreditsError
        from unittest.mock import patch
        events=[]
        m=Mission("","hello",["Codex 1"],[],events.append,self.base,chat=True)
        raw="session id: private-id\nMission: hello\nERROR: Your workspace is out of credits.\n"*2
        with patch("engine.command",return_value=["dummy"]),patch.object(m,"process",return_value=(1,"",raw)) as proc:
            with self.assertRaises(WorkspaceCreditsError) as raised:
                m.run()
        proc.assert_called_once()
        self.assertEqual(events,[])
        self.assertEqual(raised.exception.profile,"Codex 1")
        journal=(m.folder/"journal.txt").read_text(encoding="utf8")
        self.assertEqual(journal.count("hello"),1)
        self.assertEqual(journal.count("out of credits"),1)
        self.assertNotIn("private-id",journal)

    def test_ask_one_response(self):
        from unittest.mock import patch
        events=[]
        m=Mission("","hello",["Codex 1"],[],events.append,self.base,chat=True)
        with patch("engine.command",return_value=["dummy"]),patch.object(m,"process",return_value=(0,"Hi","")):
            m.run()
        self.assertEqual(events,["Codex 1  ·  Hi"])

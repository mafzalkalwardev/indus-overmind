import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from threads import Threads,apply_patch
from engine import Mission,git
from accounts import UsageLimitError,provider_error

class ThreadTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)

    def test_reopen(self):
        db=Threads(self.path)
        tid=db.add(None,"repo","Codex 2","YOU","how?")
        db.add(tid,"repo","Codex 2","OVERMIND","answer")
        db.rename(tid,"Example")
        db.db.close()
        db=Threads(self.path)
        self.addCleanup(db.db.close)
        self.assertEqual(db.recent("example"),[(tid,"Example","repo","Codex 2")])
        self.assertEqual(db.turns(tid)[1],("OVERMIND","answer"))

    def test_changes(self):
        p=self.path/"repo"
        p.mkdir()
        git(p,"init")
        file=p/"test.txt"
        file.write_bytes(b"old\n")
        git(p,"add",".")
        git(p,"commit","-m","base")
        sha=git(p,"rev-parse","HEAD")
        file.write_bytes(b"new\n")
        patchfile=self.path/"x.patch"
        git(p,"diff","--output="+str(patchfile))
        with self.assertRaises(ValueError):
            apply_patch(p,sha,patchfile)
        git(p,"restore","test.txt")
        apply_patch(p,sha,patchfile)
        self.assertEqual(file.read_text(),"new\n")

    def test_model(self):
        m=Mission("","demo",["Codex 2"],[],lambda _:None,self.path,chat=True)
        m.plan_only=True
        m.model="test-model"
        m.effort="high"
        with patch("engine.command",return_value=["fake"]) as cli,patch.object(m,"process",return_value=(0,"Answer","")):
            m.run()
            args=cli.call_args.args
            self.assertIn("test-model",args)
            self.assertIn("read-only",args)
            self.assertIn("model_reasoning_effort=high",args)

    def test_limit(self):
        self.assertIsInstance(provider_error("Codex 3",1,"","usage_limit_reached"),UsageLimitError)

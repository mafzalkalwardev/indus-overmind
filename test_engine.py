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
        self.m=Fake(self.root,"demo",["a","b"],[sys.executable,"-c",
            "from pathlib import Path; assert Path('a').exists() and Path('b').exists()"],print,self.base)

    def test_parallel(self):
        self.m.run()
        self.assertFalse((self.root/"a").exists())
        git(self.root,"apply","--check",str(self.m.folder/"review.patch"))

    def test_repair(self):
        self.m.check[-1]+="; assert Path('fixed').exists()"
        self.m.run()
        self.assertTrue((self.m.result/"fixed").exists())

    def test_failure(self):
        self.m.check[-1]="exit(1)"
        with self.assertRaisesRegex(RuntimeError,"after one repair"):
            self.m.run()
        self.assertFalse((self.m.folder/"review.patch").exists())

    def test_conflict(self):
        self.m.conflict=True
        with self.assertRaises(RuntimeError):
            self.m.run()
        self.assertFalse((self.root/"same").exists())

    def test_dirty(self):
        (self.root/"hello").write_text("user")
        with self.assertRaises(ValueError):
            self.m.run()
        self.assertEqual((self.root/"hello").read_text(),"user")

    def test_cancel(self):
        self.m.stop.set()
        with self.assertRaisesRegex(RuntimeError,"Cancelled"):
            self.m.process(self.m.check,self.root)

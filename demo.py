"""Exercise Git and test recovery without contacting a provider."""
from engine import HOME, git
from test_engine import Fake
import sys, tempfile

with tempfile.TemporaryDirectory() as tmp:
    from pathlib import Path
    root=Path(tmp)
    git(root,"init")
    (root/"README.md").write_text("Offline exercise")
    git(root,"add",".")
    git(root,"commit","-m","demo")
    demo=Fake(root,"Offline simulation",["Codex 1","Codex 2"],[sys.executable,"-c",
        "from pathlib import Path; assert all(Path(n).exists() for n in ('Codex 1','Codex 2','fixed'))"],print)
    demo.run()
    print("Simulated agents. Real Git integration and test retry.\n",demo.folder)

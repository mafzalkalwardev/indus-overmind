import json, os, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from archive_store import Archive, submit
from engine import Mission

class HistoryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.store=Archive(self.root)
        self.addCleanup(self.store.db.close)

    def test_exports(self):
        p=self.root/"archive.zip"
        g=dict(id="g",title="Plan",current_node="b",mapping={
            "a":dict(message=dict(author=dict(role="user"),content=dict(parts=["Hello"]))),
            "b":dict(parent="a",message=dict(author=dict(role="assistant"),content=dict(parts=["Answer"*15000]))),
            "c":dict(message=dict(author=dict(role="assistant"),content=dict(parts=["old branch"])))})
        c=dict(uuid="c",name="Notes",chat_messages=[dict(sender="human",text="Question"),
            dict(sender="assistant",content=[dict(type="text",text="Reply")])])
        with zipfile.ZipFile(p,"w") as z:
            z.writestr("a/conversations-000.json",json.dumps([g]))
            z.writestr("conversations.json",json.dumps([c]))
            z.writestr("unrelated.json","ignored")
        for i in range(2):
            self.assertEqual(self.store.import_file(p,"Work"),2)
        self.assertEqual(len(self.store.find()),2)
        self.assertFalse(self.store.find("old branch"))
        self.assertEqual(len(self.store.find("Reply")),1)
        self.assertEqual(len(self.store.find("hello")),1)
        self.store.import_file(p,"Personal")
        self.assertEqual(len(self.store.find("hello")),2)

    def test_cloud_pages(self):
        page={"tasks":[{"id":"task_x","title":"Build","status":"queued"}],"next_cursor":"page2"}
        self.assertEqual(self.store.tasks("Codex 1",page),(1,"page2"))
        self.store.tasks("Codex 2",page)
        page["tasks"][0]["status"]="finished"
        self.store.tasks("Codex 1",page)
        self.assertEqual(len(self.store.find()),2)
        self.assertEqual(len(self.store.find("finished")),1)

    @patch("archive_store.cloud")
    def test_submit(self,cli):
        submit("Codex 1","env_abc","main","fix the docs")
        cli.assert_called_once_with("Codex 1","exec","--env","env_abc","--branch","main","--","fix the docs")
        with self.assertRaises(ValueError):
            submit("Codex 1","","main","test")

    def test_index(self):
        m=Mission("","old history\nCurrent request: New question",["Codex 2"],[],print,self.root,chat=True)
        m.current_prompt="New question"
        with patch.object(m,"ask",side_effect=lambda *args:m.log("Example answer")):
            m.run()
        self.store.index_runs()
        self.store.index_runs()
        self.assertEqual(len(self.store.find("example answer")),1)
        self.assertEqual(self.store.find()[0][2],"New question")
        self.assertFalse(self.store.find("old history"))

    def test_markdown(self):
        p=self.root/"review.md"
        p.write_text("Change the layout")
        self.store.import_file(p,"Cursor")
        self.assertEqual(len(self.store.find("Cursor")),1)

    @unittest.skipUnless(os.name=="nt" or os.getenv("DISPLAY"),"GUI")
    def test_cloud_window(self):
        import tkinter as tk
        import cloud_ui
        root=tk.Tk()
        root.withdraw()
        try:
            panel=cloud_ui.window(root,"Codex 1",self.root)
            root.update_idletasks()
            tabs=next(x for x in panel.winfo_children() if isinstance(x,cloud_ui.ttk.Notebook))
            self.assertEqual(len(tabs.tabs()),2)
            tabs.select(1)
            panel.after(500,panel.destroy)
            root.wait_window(panel)
        finally:
            root.destroy()

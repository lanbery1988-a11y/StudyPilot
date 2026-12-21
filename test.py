import json
from pathlib import Path
import subprocess
import sys
import unittest
import zipfile
from server import bank, run

q = json.loads(Path("example.json").read_text(encoding="utf-8"))[0]
args = dict(subject=q["subject"], count=5)


class Tests(unittest.TestCase):
    def test_bundle(self):
        with zipfile.ZipFile("studypilot.zip") as z:
            path = "studypilot/SKILL.md"
            self.assertEqual(z.namelist(), [path])
            self.assertEqual(z.read(path), Path(path).read_bytes())

    def test_filter(self):
        self.assertEqual(bank([dict(q, verified="true"), dict(q, verified=False)]), {})
        self.assertEqual(bank(json.loads(Path("template.json").read_text())), {})

    def test_invalid(self):
        with self.assertRaises(ValueError):
            bank([q,q])
        with self.assertRaises(ValueError):
            bank([dict(q, answer=["X"])])

    def test_rank(self):
        data = bank([q,dict(q,id="a",kind="past",year=2020,topic="other"),
                     dict(q,id="b",kind="past",year=2020),dict(q,id="c",kind="past",year=2021)])
        result = run(data,"quiz",args)
        self.assertEqual([x["id"] for x in result], ["b","c","a","demo1"])
        self.assertFalse(any("answer" in x or "source" in x for x in result))

    def test_plan(self):
        plan = run({},"study_plan",dict(start="2028-02-27",exam="2028-03-01",
                   subjects=["a","b"],minutes=15,skip=["2028-02-28"]))
        self.assertEqual([x["subject"] for x in plan], ["a","b"])
        self.assertEqual(plan[-1]["day"],"2028-02-29")

    def test_grading(self):
        for choices,guess,score,due in [(["A"],False,0,True),(["B"],True,1,True),
                                        ([],False,0,False),(["B"],False,1,False)]:
            response = dict(id="demo1",choices=choices,guessed=guess)
            result = run(bank([q]),"grade",dict(day="2026-12-30",responses=[response]))
            self.assertEqual(result["score"],score)
            self.assertEqual(result["items"]["demo1"]["review"],
                             ["2027-01-02","2027-01-06","2027-01-20"] if due else [])

    def test_stdio(self):
        calls = [{"method":"initialize","id":1,"params":{"protocolVersion":"2025-06-18"}},
                 {"method":"notifications/initialized"},{"method":"tools/list","id":2},
                 {"method":"tools/call","id":3,"params":{"name":"quiz","arguments":args}}]
        payload = "".join(json.dumps(dict(x,jsonrpc="2.0"))+"\n" for x in calls)
        raw = subprocess.check_output([sys.executable,"-B","server.py","example.json"],
                                      input=payload.encode(),timeout=5)
        init, tools, quiz = [json.loads(x)["result"] for x in raw.splitlines()]
        self.assertEqual(init["protocolVersion"],"2025-06-18")
        self.assertEqual(len(tools["tools"]),3)
        self.assertIn("demo1",quiz["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()

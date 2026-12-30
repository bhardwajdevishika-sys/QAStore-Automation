"""Start an isolated app instance, run all tests, and generate an honest HTML report."""
import argparse
import html
import json
import os
import platform
import sys
import threading
import time
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from app.server import make_server

REPORTS = Path("reports")

class ReportResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []
    def startTest(self, test):
        self.started = time.perf_counter()
        self.current = {"id": test.id(), "name": test.shortDescription() or str(test), "status": "PASS", "detail": ""}
        super().startTest(test)
    def addFailure(self, test, err):
        self.current.update(status="FAIL", detail=self._exc_info_to_string(err, test))
        super().addFailure(test, err)
    def addError(self, test, err):
        if hasattr(self, "current") and self.current["id"] == test.id():
            self.current.update(status="ERROR", detail=self._exc_info_to_string(err, test))
        else:
            self.records.append({"id":test.id(),"name":str(test),"status":"ERROR","detail":self._exc_info_to_string(err,test),"duration":0})
        super().addError(test, err)
    def addSkip(self, test, reason):
        self.current.update(status="SKIP", detail=reason)
        super().addSkip(test, reason)
    def addSubTest(self, test, subtest, err):
        if err:
            self.current.update(status="FAIL", detail=self.current["detail"] + self._exc_info_to_string(err, subtest))
        super().addSubTest(test, subtest, err)
    def stopTest(self, test):
        self.current["duration"] = round(time.perf_counter()-self.started, 3)
        self.records.append(self.current)
        super().stopTest(test)

def collect_tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from collect_tests(item)
        else:
            yield item

def write_reports(records, duration, infrastructure, selected_suite):
    REPORTS.mkdir(exist_ok=True)
    counts = Counter(r["status"] for r in records)
    date = datetime.now(timezone.utc).isoformat(timespec="seconds")
    result = {"generated_at":date,"duration_seconds":round(duration,2),"environment":{"python":platform.python_version(),"browser":"Chromium (headless)"},"counts":dict(counts),"suite":selected_suite,"infrastructure_errors":infrastructure,"tests":records}
    (REPORTS/"results.json").write_text(json.dumps(result,indent=2))
    suite = ET.Element("testsuite",name="QAStore",tests=str(len(records)),failures=str(counts["FAIL"]),errors=str(counts["ERROR"]),skipped=str(counts["SKIP"]+counts["BLOCKED"]),time=str(round(duration,2)))
    for record in records:
        testcase = ET.SubElement(suite,"testcase",name=record["name"],classname=record["id"].rsplit(".",1)[0],time=str(record["duration"]))
        if record["status"]!="PASS":
            node = ET.SubElement(testcase, {"FAIL":"failure","ERROR":"error","SKIP":"skipped","BLOCKED":"skipped"}[record["status"]])
            node.text=record["detail"]
    ET.ElementTree(suite).write(REPORTS/"junit.xml",encoding="utf-8",xml_declaration=True)
    rows = "".join(f'<tr data-status="{r["status"]}"><td>{html.escape(r["name"])}</td><td><span class="{r["status"].lower()}">{r["status"]}</span></td><td>{r["duration"]:.3f}s</td><td>{("<details><summary>Log</summary><pre>"+html.escape(r["detail"])+"</pre></details>") if r["detail"] else "—"}</td></tr>' for r in records)
    pct = round(counts["PASS"]/len(records)*100) if records else 0
    (REPORTS/"index.html").write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>QAStore Test Report</title><style>
    *{{box-sizing:border-box}}body{{font:15px system-ui;color:#192d24;background:#f4f7f4;margin:0}}main{{max-width:1000px;margin:auto;padding:32px 20px}}header{{background:#173d30;color:#fff;border-radius:18px;padding:28px;margin-bottom:22px}}h1{{margin:8px 0}}.meta{{opacity:.8;font-size:13px}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin-bottom:22px}}.metric{{padding:16px;border:1px solid #d2ded5;background:#fff;border-radius:12px}}.metric b{{font-size:30px;display:block}}.metric span{{color:#63786d}}.bar{{height:14px;background:#dce3dc;border-radius:10px;overflow:hidden;margin-top:14px}}.bar div{{height:100%;background:#63b28a}}.panel{{background:white;border:1px solid #d2ded5;border-radius:13px;padding:18px;overflow:auto}}table{{width:100%;border-collapse:collapse;text-align:left}}td,th{{padding:12px;border-bottom:1px solid #e5ebe6;vertical-align:top}}th{{font-size:13px;color:#5f7468}}.pass,.fail,.error,.skip{{font-weight:700;padding:5px 9px;border-radius:6px;white-space:nowrap}}.pass{{background:#d5f0df;color:#21653b}}.fail,.error{{background:#ffe3df;color:#9e251e}}.skip,.blocked{{background:#f9eac7;color:#795313}}button{{font:inherit;border:1px solid #d2ded5;background:white;padding:8px 12px;border-radius:8px;cursor:pointer}}pre{{max-width:400px;white-space:pre-wrap;font-size:11px}}.filters{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px}}footer{{color:#65776c;margin-top:18px;font-size:12px}}</style><main><header><div class="meta">QA AUTOMATION / EXECUTION REPORT</div><h1>QAStore quality dashboard</h1><div class="meta">Suite: {html.escape(selected_suite)} · Generated {date} · Python {platform.python_version()} · Chromium</div><div class="bar"><div style="width:{pct}%"></div></div><p>{pct}% pass rate</p></header><section class="metrics"><div class="metric"><span>Total tests</span><b>{len(records)}</b></div><div class="metric"><span>Passed</span><b>{counts['PASS']}</b></div><div class="metric"><span>Failed / error</span><b>{counts['FAIL']+counts['ERROR']}</b></div><div class="metric"><span>Blocked / skipped</span><b>{counts['BLOCKED']+counts['SKIP']}</b></div><div class="metric"><span>Duration</span><b>{duration:.1f}s</b></div></section><section class="panel"><h2>Test execution</h2><div class="filters"><button onclick="filter('ALL')">All tests</button><button onclick="filter('PASS')">Passed</button><button onclick="filter('FAIL')">Failures / errors</button><button onclick="filter('BLOCKED')">Blocked</button><button onclick="filter('SKIP')">Skipped</button></div><table><thead><tr><th>Scenario</th><th>Result</th><th>Time</th><th>Details</th></tr></thead><tbody>{rows}</tbody></table></section><footer>Generated from unittest results; blocked scenarios were not executed. Demo app only; this report is not a security certification.</footer></main><script>function filter(s){{document.querySelectorAll('tbody tr').forEach(r=>r.hidden=s!=='ALL'&&r.dataset.status!==s&&!(s==='FAIL'&&r.dataset.status==='ERROR'));}}</script></html>""")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--suite",choices=["all","api","ui"],default="all")
    args=parser.parse_args()
    start=time.perf_counter()
    with make_server(port=0) as server:
        os.environ["QA_BASE_URL"]=f"http://127.0.0.1:{server.server_address[1]}"
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            pattern={"all":"test*.py","api":"test_api.py","ui":"test_ui.py"}[args.suite]
            suite=unittest.defaultTestLoader.discover("tests",pattern=pattern)
            planned=[(t.id(),t.shortDescription() or str(t)) for t in collect_tests(suite)]
            result=unittest.TextTestRunner(verbosity=2,resultclass=ReportResult).run(suite)
        finally:
            server.shutdown()
            thread.join()
    plan_ids={i for i,_ in planned}
    infrastructure=[r for r in result.records if r["id"] not in plan_ids]
    records=[r for r in result.records if r["id"] in plan_ids]
    seen={r["id"] for r in records}
    for test_id,name in planned:
        if test_id not in seen:
            records.append({"id":test_id,"name":name,"status":"BLOCKED","detail":"Test not executed because suite setup failed. See infrastructure_errors in results.json.","duration":0})
    write_reports(records,time.perf_counter()-start,infrastructure,args.suite)
    sys.exit(0 if result.wasSuccessful() else 1)

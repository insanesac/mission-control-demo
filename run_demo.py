"""Local sample workers; no LLM calls and no production access."""
import argparse
import hashlib
import html
import json
from pathlib import Path
from orchestrator import Task, Scheduler

class LocalWorker:
    def __init__(self, transient_error=True):
        self.transient_error = transient_error

    def execute(self, task, workspace, attempt):
        if task.role == "developer":
            file = workspace / "units.py"
            file.write_text("def celsius_to_fahrenheit(celsius):\n    return celsius * 9 / 5 + 32\n")
            return {"verified": file.is_file(), "artifact": file.name,
                    "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
        if task.role == "writer":
            file = workspace / "README.md"
            file.write_text("# Temperature converter\n\nConvert Celsius to Fahrenheit.\n")
            return {"verified": file.is_file(), "artifact": file.name,
                    "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
        if task.role == "qa":
            if self.transient_error and attempt == 1:
                raise RuntimeError("Simulated temporary worker failure")
            # Execute only the fixed, locally generated sample module.
            import importlib.util
            spec = importlib.util.spec_from_file_location("sample_units", workspace / "units.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            cases = [(0,32),(100,212),(-40,-40)]
            passed = sum(module.celsius_to_fahrenheit(x)==y for x,y in cases)
            return {"verified": passed==len(cases), "tests_passed": passed,
                    "tests_total":len(cases)}
        raise ValueError("Unknown role")

def plan():
    return [Task("implement","developer"),Task("document","writer"),
            Task("validate","qa",("implement","document"))]

def render(report, path):
    rows = "".join("<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
        e["seconds"], html.escape(e["task"]), html.escape(e["state"]),
        html.escape(json.dumps({k:v for k,v in e.items() if k not in ("seconds","task","state")})))
        for e in report["events"])
    path.write_text("""<!doctype html><html lang="en"><meta charset="utf-8">
<title>Mission Control | Run evidence</title><style>
body{background:#101827;color:#dce8f5;font:16px system-ui;max-width:1000px;margin:50px auto;padding:20px}
h1{font-size:36px}p{color:#a8bfd6}table{width:100%;border-collapse:collapse}
td,th{text-align:left;padding:13px;border-bottom:1px solid #34475c;overflow-wrap:anywhere}
th{color:#65ddbe}code{color:#65ddbe}td:last-child{font-size:12px}
</style><h1>Mission Control</h1><p>Local orchestration demo · recorded execution evidence</p>
<h2>Run status: """ + ("PASS" if report["success"] else "FAIL") + """</h2>
<p>Implementation + documentation → QA → evidence</p>
<table><thead><tr><th>Time (s)</th><th>Task</th><th>State</th><th>Evidence / reason</th></tr></thead><tbody>"""
        +rows+"</tbody></table></html>",encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path("demo-output"))
    args=parser.parse_args()
    report=Scheduler(plan(),LocalWorker(),args.output/"workspace").run()
    (args.output/"report.json").write_text(json.dumps(report,indent=2))
    render(report,args.output/"report.html")
    print(json.dumps({"states":report["states"],"attempts":report["attempts"],
                      "success":report["success"]},indent=2))
    raise SystemExit(0 if report["success"] else 1)

"""Run identical requests against two fresh, deterministic databases."""
import json
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

root = Path(__file__).resolve().parents[1]
evidence = root / "evidence"
evidence.mkdir(exist_ok=True)

def metrics():
    with urlopen("http://127.0.0.1:8095/metrics", timeout=2) as response:
        return json.load(response)

def measure(mode):
    db = evidence / (mode + ".sqlite3")
    if db.exists():
        raise SystemExit(f"Move {db} to a backup before repeating this run")
    args = [sys.executable, "app.py", "--no-browser", "--db", str(db)]
    if mode == "before":
        args.append("--no-cache")
    with subprocess.Popen(args, cwd=root) as process:
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Server failed to start")
                try:
                    metrics()
                    break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError("Server did not start in time")
            run = subprocess.run(["k6","run","--quiet","-e","MODE="+mode,"load/compare.js"],
                                 cwd=root, check=True, text=True, capture_output=True)
            result = json.loads(run.stdout.split("K6_RESULT ")[1].splitlines()[0])
            result["cache"] = metrics()
            stats = result["cache"]
            assert result["requests"] == 2400 and result["checks"] == 1
            assert stats["hits"] + stats["misses"] + stats["bypass"] == 2400
            print("MEASURED", json.dumps(result), flush=True)
            (evidence / (mode+".json")).write_text(json.dumps(result,indent=2))
        finally:
            process.terminate()

if __name__ == "__main__":
    for mode in ("before","after"):
        measure(mode)

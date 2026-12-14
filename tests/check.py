"""Check Grafana layout and parse all panel queries with Prometheus' own parser."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
dashboard = json.loads((root / "dashboards/spark.json").read_text())
tool = os.environ.get("PROMTOOL", "promtool")
ids = set()
rules = []


def inspect(panels):
    cells = set()
    for panel in panels:
        ident = panel["id"]
        assert ident not in ids, ident
        ids.add(ident)
        pos = panel["gridPos"]
        assert 0 <= pos["x"] < pos["x"] + pos["w"] <= 24 and pos["h"] > 0
        for x in range(pos["x"], pos["x"] + pos["w"]):
            for y in range(pos["y"], pos["y"] + pos["h"]):
                assert (x, y) not in cells, panel["title"]
                cells.add((x, y))
        if panel["type"] == "row":
            inspect(panel["panels"])
            continue
        assert panel["targets"], panel["title"]
        for target in panel["targets"]:
            expr = target["expr"].replace("$__rate_interval", "1m")
            expr = expr.replace("$__range_s", "1800").replace("$__range", "30m")
            rules.append({"record": f"panel_{ident}_{target['refId']}", "expr": expr})


inspect(dashboard["panels"])
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "queries.yml"
    path.write_text(json.dumps({"groups": [{"name": "queries", "rules": rules}]}))
    subprocess.run([tool, "check", "rules", str(path)], check=True)
subprocess.run([tool, "check", "config", "prometheus/prometheus.yml"], cwd=root, check=True)
subprocess.run([tool, "test", "rules", "tests/alerts.yml"], cwd=root, check=True)

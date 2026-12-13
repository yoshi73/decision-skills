"""The browser demo (docs/decide.js) must give the same numbers as decide.py.
Skipped when Node.js is not installed."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "decision-engineering" / "scripts"))
import decide  # noqa: E402

RUNNER = """
const D = require(process.argv[1]);
const spec = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const fn = {choose: D.runChoose, cost: D.runCost, risk: D.runRisk}[process.argv[2]];
process.stdout.write(JSON.stringify(fn(spec)));
"""

PY = {"choose": decide.run_choose, "cost": decide.run_cost, "risk": decide.run_risk}


def close(a, b, tol=1e-3):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ParityTest(unittest.TestCase):
    def run_js(self, cmd, spec):
        out = subprocess.run(["node", "-e", RUNNER, str(ROOT / "docs" / "decide.js"), cmd],
                             input=json.dumps(spec), capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_examples(self):
        for f in sorted((ROOT / "examples").glob("*.json")):
            cmd = f.stem.split(".")[0].split("-")[-1]
            spec = json.loads(f.read_text(encoding="utf-8"))
            py, js = PY[cmd](spec), self.run_js(cmd, spec)
            with self.subTest(example=f.name):
                if cmd == "choose":
                    self.assertEqual([r["option"] for r in py["ranking"]], [r["option"] for r in js["ranking"]])
                    for a, b in zip(py["ranking"], js["ranking"]):
                        self.assertTrue(close(a["score"], b["score"]))
                    for a, b in zip(py["sensitivity"], js["sensitivity"]):
                        self.assertEqual(a["criterion"], b["criterion"])
                        self.assertTrue(close(a["to"] or 0, b["to"] or 0))
                    for a, b in zip(py["consistency"], js["consistency"]):
                        self.assertTrue(close(a["cr"], b["cr"]))
                elif cmd == "cost":
                    for a, b in zip(py["totals"], js["totals"]):
                        self.assertEqual(a["option"], b["option"])
                        self.assertTrue(close(a["total"], b["total"]))
                    self.assertEqual([x["month"] for x in py["breakeven_horizon"]],
                                     [x["month"] for x in js["breakeven_horizon"]])
                    if "sweep" in py:
                        for a, b in zip(py["sweep"]["crossings"], js["sweep"]["crossings"]):
                            self.assertTrue(close(a["value"], b["value"]))
                else:
                    self.assertEqual(py["picks"], js["picks"])
                    for a, b in zip(py["table"], js["table"]):
                        self.assertTrue(close(a.get("ev", 0), b.get("ev", 0)))


if __name__ == "__main__":
    unittest.main()


class PresetsUpToDate(unittest.TestCase):
    def test_presets_match_examples(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build_demo_presets
        self.assertEqual((ROOT / "docs" / "presets.js").read_text(encoding="utf-8"), build_demo_presets.build(),
                         "Run: python3 tools/build_demo_presets.py")

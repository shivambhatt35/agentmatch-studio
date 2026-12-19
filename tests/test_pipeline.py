"""Integration: five agents in one process, real Agent Chat Protocol messages (takes ~10 s)."""
import pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent

class Pipeline(unittest.TestCase):
    def test_showrunner_chains_three_agents(self):
        r = subprocess.run([sys.executable, str(ROOT / "demo" / "run_local_demo.py")], capture_output=True, text=True, timeout=120, cwd=ROOT)
        out = r.stdout
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        for hop in ("showrunner -> agentmatch", "agentmatch -> showrunner", "showrunner -> teamplanner",
                    "teamplanner -> showrunner", "showrunner -> spillthetea", "spillthetea -> showrunner", "showrunner -> you"):
            self.assertIn(hop, out)
        self.assertIn("where the tale stands for now", out)
        (ROOT / "private_keys.json").unlink(missing_ok=True)

if __name__ == "__main__":
    unittest.main(verbosity=2)

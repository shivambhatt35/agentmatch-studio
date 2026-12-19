"""Regenerate web/index.html from tools/index.template.html, embedding the concept tables from core/matching.py
so the browser and the agents always score identically.   python tools/build_web.py"""
import json, pathlib, sys
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from core import matching
tpl = (root / "tools" / "index.template.html").read_text()
out = tpl.replace("__CONCEPTS__", json.dumps(matching.CONCEPTS)).replace("__PIPELINE__", json.dumps(matching.PIPELINE))
(root / "web" / "index.html").write_text(out)
print("wrote web/index.html", len(out), "bytes")

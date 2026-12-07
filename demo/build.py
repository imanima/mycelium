"""Build the live demo page: python demo/build.py  ->  demo/mycelium-demo.html

The page is one self-contained file. Every number on it is exported from the code by export_data.py.
"""
import json
import pathlib

import export_data

HERE = pathlib.Path(__file__).parent
data = json.dumps(export_data.main(), ensure_ascii=False).replace("</", "<\\/")
html = (HERE / "template.html").read_text().replace("/*__DATA__*/", data)
(HERE / "mycelium-demo.html").write_text(html)
print("wrote demo/mycelium-demo.html", len(html), "bytes")

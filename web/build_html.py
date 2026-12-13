"""Assemble the standalone offline HTML from the template, the bundled fonts and the model's data.

Model: claude-opus-5-5, effort high. Usage: python3 web/build_html.py --release release/v0.1.0
No arithmetic on figures happens here or in the page: values come from sim-data.json.
"""
import argparse
import base64
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True)
    a = ap.parse_args()
    data_path = os.path.join(a.release, "data", "sim-data.json")
    raw = open(data_path).read()
    d = json.loads(raw)
    t = open(os.path.join(HERE, "template.html")).read()
    font = base64.b64encode(open(os.path.join(HERE, "fonts", "archivo.woff2"), "rb").read()).decode()
    font_exp = base64.b64encode(open(os.path.join(HERE, "fonts", "archivo-expanded.woff2"), "rb").read()).decode()
    html = (t.replace("__FONT__", font).replace("__FONT_EXP__", font_exp)
             .replace("__VERSION__", d["model_version"]).replace("__BUILT__", d["built"])
             .replace("__DATA__", raw.replace("</", "<\\/")))
    out = os.path.join(a.release, "Tenara-Lismore-simulator.html")
    with open(out, "w") as f:
        f.write(html)
    print(out, os.path.getsize(out))


if __name__ == "__main__":
    main()

"""Add checksums of every release file (HTML, slides, maps, video) to manifest.json. Standard library only.
Usage: python3 tools/finalise_manifest.py <release dir>"""
import hashlib, json, os, sys
out = sys.argv[1]
m = json.load(open(os.path.join(out, "manifest.json")))
files = {}
for dp, _, fns in os.walk(out):
    for fn in sorted(fns):
        rel = os.path.relpath(os.path.join(dp, fn), out)
        if rel == "manifest.json":
            continue
        h = hashlib.sha256(open(os.path.join(dp, fn), "rb").read()).hexdigest()
        files[rel] = h
m["outputs_sha256"] = dict(sorted(files.items()))
json.dump(m, open(os.path.join(out, "manifest.json"), "w"), indent=1, default=str)
print(len(files), "files checksummed")

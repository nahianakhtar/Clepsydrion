"""Validate exported STL (closed oriented 2-manifold, chi = 2, unit normals) and DXF (ezdxf parse + audit)."""
import json, struct, sys, pathlib, collections
import ezdxf
out = pathlib.Path(sys.argv[1]); br = json.load(open(out / "browser_result.json")); res = {}
stl = out / br["exports"]["exStl"]["file"]; b = stl.read_bytes(); n = struct.unpack("<I", b[80:84])[0]
assert len(b) == 84 + 50 * n
V = {}; edges = collections.Counter(); unit = True
for k in range(n):
    f = struct.unpack("<12fH", b[84 + 50 * k: 84 + 50 * (k + 1)])
    nn = f[0:3]; unit &= abs(sum(x * x for x in nn) ** 0.5 - 1) < 1e-4
    ids = [V.setdefault(tuple(round(x, 4) for x in f[3 + 3 * j: 6 + 3 * j]), len(V)) for j in range(3)]
    for a, c in ((ids[0], ids[1]), (ids[1], ids[2]), (ids[2], ids[0])): edges[(a, c)] += 1
oriented = all(edges[(c, a)] == 1 and m == 1 for (a, c), m in edges.items())
E = len(edges) // 2; chi = len(V) - E + n
res["stl"] = {"triangles": n, "vertices": len(V), "edges": E, "euler_chi": chi, "oriented_closed": oriented, "unit_normals": unit,
              "header": b[:80].decode("ascii").strip()}
dxf = out / br["exports"]["exDxf"]["file"]; doc = ezdxf.readfile(dxf); aud = doc.audit()
cnt = collections.Counter(e.dxftype() for e in doc.modelspace())
res["dxf"] = {"version": doc.dxfversion, "entities": dict(cnt), "layers": sorted(l.dxf.name for l in doc.layers), "audit_errors": len(aud.errors)}
vp = br["viewports"]
res["browser"] = {"errors": len(br["errors"]), "viewports": len(vp), "overflow": [k for k, v in vp.items() if v["overflowX"]],
                  "small_targets": sum(r["smallCount"] for v in vp.values() for r in v["views"].values()),
                  "kernel_vs_mpmath": br["kernel"], "merkle_root_matches": br["merkle"]["root"] == br["merkle"]["published"]}
res["pass"] = bool(oriented and unit and chi == 2 and doc.dxfversion == "AC1009" and cnt["3DFACE"] > 0 and not aud.errors
                   and not br["errors"] and not res["browser"]["overflow"] and res["browser"]["small_targets"] == 0
                   and all(e < 1e-7 for e in br["kernel"].values()) and res["browser"]["merkle_root_matches"])
print(json.dumps(res, indent=1))

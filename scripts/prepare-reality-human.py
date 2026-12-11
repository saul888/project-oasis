import hashlib,json,struct,os
from pathlib import Path
root=Path(os.environ.get("OASIS_HUMAN_DIR","world-reality-lab"))
assert str(root) in ("world-reality-lab","world-human-studio")
raw=(root/"genesis-human.vrm").read_bytes()
meta=json.loads((root/"genesis-human.json").read_text())
assert hashlib.sha256(raw).hexdigest()==meta["sha256"]
assert meta["original_sha256"]=="52301ea1913b9137d5bd73ade4c7f7e464195a9d5f07a84f0eda6e05b5a4307e"
n,kind=struct.unpack_from("<II",raw,12)
assert kind==0x4e4f534a
doc=json.loads(raw[20:20+n])
vrm=doc["extensions"].pop("VRM")
bones={b["bone"]:doc["nodes"][b["node"]]["name"] for b in vrm["humanoid"]["humanBones"]}
for k in ["leftUpperLeg","rightUpperLeg","leftLowerLeg","rightLowerLeg","leftUpperArm","rightUpperArm","hips","head"]:
    assert k in bones
for field in ["extensionsUsed","extensionsRequired"]:
    if field in doc: doc[field]=[x for x in doc[field] if x!="VRM"]
# Preserve normalized mesh and inverse bind matrices; use ordinary glTF materials.
js=json.dumps(doc,separators=(",",":")).encode()
js+=b" "*((-len(js))%4)
tail=raw[20+n:]
glb=struct.pack("<III",0x46546c67,2,20+len(js)+len(tail))+struct.pack("<II",len(js),kind)+js+tail
(root/"human.glb").write_bytes(glb)
(root/"human.json").write_text(json.dumps({"source":meta["source"],"license":"MIT","copyright":meta["copyright"],"sha256":hashlib.sha256(glb).hexdigest(),"bytes":len(glb),"bones":bones},indent=2))
print("REALITY_HUMAN",len(glb),len(bones))

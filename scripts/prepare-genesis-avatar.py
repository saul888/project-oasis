"""Import a single licensed, rigged VRM candidate without extracting arbitrary ZIP paths."""
import hashlib
import io
import json
import pathlib
import struct
import urllib.request
import urllib.parse
import zipfile

SOURCE = "https://shapeweld.com/media/vrm/rocketbox-male-adult-01/rocketbox-male-adult-01.zip?v=20261124"
LIMIT = 24 * 1024 * 1024
OUT = pathlib.Path("world-genesis")

def main():
    if (OUT / "db.sqlite").exists():
        raise RuntimeError("Existing world found; do not replace its avatar automatically")
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "ProjectOASIS/0.3 preview asset importer"})
    with urllib.request.urlopen(req, timeout=45) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https" or final.hostname != "shapeweld.com":
            raise ValueError("Unexpected source host")
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Avatar archive exceeds budget")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files = [i for i in z.infolist() if not i.is_dir()]
        if sum(i.file_size for i in files) > LIMIT:
            raise ValueError("Uncompressed archive exceeds budget")
        avatars = [i for i in files if i.filename.lower().endswith(".vrm")]
        if len(avatars) != 1:
            raise ValueError("Expected exactly one VRM")
        model = z.read(avatars[0])
        notices = []
        for i in files:
            if i.filename.lower().endswith((".txt", ".md")) and i.file_size < 100000:
                notices.append(z.read(i).decode("utf-8", errors="replace"))
    notice = "\n\n".join(notices)
    if "MIT License" not in notice or "Microsoft" not in notice or "Permission is hereby granted" not in notice:
        raise ValueError("Original license notice missing")
    magic, version, total = struct.unpack_from("<III", model)
    n, chunk = struct.unpack_from("<II", model, 12)
    if magic != 0x46546C67 or version != 2 or total != len(model) or chunk != 0x4E4F534A or n > len(model)-20:
        raise ValueError("Invalid VRM container")
    gltf = json.loads(model[20:20+n].decode())
    ext = gltf.get("extensions", {})
    vrm = ext.get("VRM") or ext.get("VRMC_vrm")
    if not vrm or not gltf.get("skins"):
        raise ValueError("Missing humanoid rig")
    human = vrm.get("humanoid", {}).get("humanBones", {})
    bones = set(human if isinstance(human, dict) else [b.get("bone") for b in human])
    if not {"hips","head","leftUpperArm","rightUpperArm","leftUpperLeg","rightUpperLeg"}.issubset(bones):
        raise ValueError("Incomplete humanoid bones")
    for entry in gltf.get("buffers", []) + gltf.get("images", []):
        if entry.get("uri") and not entry["uri"].startswith("data:"):
            raise ValueError("External asset URI forbidden")
    if len(model) > 15 * 1024 * 1024:
        raise ValueError("VRM exceeds budget")
    OUT.mkdir(exist_ok=True)
    digest = hashlib.sha256(model).hexdigest()
    info = {"source": SOURCE, "origin": "https://github.com/microsoft/Microsoft-Rocketbox", "license": "MIT", "copyright": "Copyright (c) 2020 Microsoft", "sha256": digest, "bytes":len(model), "bones":len(bones)}
    (OUT / "genesis-human.vrm").write_bytes(model)
    (OUT / "genesis-human-LICENSE.txt").write_text(notice, encoding="utf-8")
    (OUT / "genesis-human.json").write_text(json.dumps(info,indent=2)+"\n")
    print("GENESIS_AVATAR "+json.dumps(info))

if __name__ == "__main__":
    main()

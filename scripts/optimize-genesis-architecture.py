import hashlib
import io
import json
import os
from pathlib import Path
from PIL import Image

root = Path(os.environ.get("OASIS_GENESIS_DIR", "world-genesis"))
if str(root) not in ("world-genesis", "world-genesis-next"):
    raise ValueError("Unexpected Genesis directory")
folder = root / "architecture-candidate"
manifest = json.loads((folder / "manifest.json").read_text())
model = json.loads((folder / "model.gltf").read_text())
assert manifest["name"] == "modular_urban_apartments_facade" and manifest["license"] == "CC0"
out = folder / "optimized"
out.mkdir(exist_ok=True)
records = []
for i, image in enumerate(model["images"]):
    uri = image["uri"]
    source = (folder / uri).resolve()
    if not source.is_relative_to(folder.resolve()):
        raise ValueError("Unsafe texture path")
    original = source.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    assert any(r["sha256"] == digest and r["bytes"] == len(original) for r in manifest["sources"])
    with Image.open(io.BytesIO(original)) as im:
        if im.format != "JPEG" or max(im.size) > 2048:
            raise ValueError("Unexpected source texture")
        # Do not alter the original file; retain source hash and derived image hash.
        im = im.convert("RGB")
        im.thumbnail((512, 512), Image.Resampling.LANCZOS)
        dest = out / f"{i}.jpg"
        im.save(dest, format="JPEG", quality=88, optimize=True, subsampling=0)
    data = dest.read_bytes()
    records.append({"index": i, "original": uri, "sourceSha256": digest,
                    "file": dest.name, "sha256": hashlib.sha256(data).hexdigest(),
                    "bytes": len(data)})
assert sum(r["bytes"] for r in records) < 2 * 1024 * 1024
(out / "manifest.json").write_text(json.dumps(records, indent=2) + "\n")
print("ARCHITECTURE_TEXTURE_BUDGET", sum(r["bytes"] for r in records))

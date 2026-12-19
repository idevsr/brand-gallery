"""Rebuild the encrypted gallery from ~/Code/personal-brand.

Run with a Python that has Pillow and cryptography:
    ~/.cache/personal-brand/optics-venv/bin/python build.py
"""
import hashlib, hmac, io, json, os, secrets
from pathlib import Path
from PIL import Image
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SRC = Path.home() / "Code/personal-brand"
ROOTS = ["directions", ".claude/skills/brand-image-gen/proof"]
PINNED = ["directions/shortlist/posters", "directions/shortlist"]
PASSWORD = (Path.home() / ".config/personal-brand/gallery-password").read_text().strip()
OUT = Path(__file__).parent
ITERATIONS = 310_000

salt_file = OUT / "salt.json"
if not salt_file.exists():
    salt_file.write_text(json.dumps({"salt": secrets.token_hex(16), "iterations": ITERATIONS}))
kdf = json.loads(salt_file.read_text())
key = hashlib.pbkdf2_hmac("sha256", PASSWORD.encode(), bytes.fromhex(kdf["salt"]), kdf["iterations"])
aes = AESGCM(key)


def encrypt(data):
    iv = os.urandom(12)
    return iv + aes.encrypt(iv, data, None)


def jpeg(img, edge):
    img = img.copy()
    img.thumbnail((edge, edge), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=88, optimize=True)
    return buf.getvalue()


def sources():
    for root in ROOTS:
        for p in sorted((SRC / root).rglob("*")):
            rel = p.relative_to(SRC)
            if (p.suffix.lower() in (".png", ".jpg", ".jpeg") and not p.name.endswith("-300.png")
                    and "refs" not in rel.parts and "research" not in rel.parts):
                yield p, rel


(OUT / "d").mkdir(exist_ok=True)
items, keep = [], set()
for p, rel in sources():
    mtime = int(p.stat().st_mtime)
    # Name derives from the key, so unchanged images keep their file and leak nothing.
    name = hmac.new(key, f"{rel}|{mtime}".encode(), "sha256").hexdigest()[:20]
    full, thumb = f"d/{name}.bin", f"d/{name}t.bin"
    with Image.open(p) as im:
        img = im.convert("RGB")
    if not (OUT / full).exists():
        (OUT / full).write_bytes(encrypt(jpeg(img, 2400)))
        (OUT / thumb).write_bytes(encrypt(jpeg(img, 640)))
    keep |= {full, thumb}
    items.append({"path": str(rel), "folder": str(rel.parent), "mtime": mtime,
                  "file": full, "thumb": thumb, "w": img.width, "h": img.height})

for f in (OUT / "d").iterdir():
    if f"d/{f.name}" not in keep:
        f.unlink()

folders = {}
for it in items:
    folders.setdefault(it["folder"], []).append(it)
for files in folders.values():
    files.sort(key=lambda it: -it["mtime"])
order = sorted(folders, key=lambda f: (f not in PINNED, PINNED.index(f) if f in PINNED else 0,
                                       -max(it["mtime"] for it in folders[f])))
manifest = [{"folder": f, "items": folders[f]} for f in order]
(OUT / "manifest.bin").write_bytes(encrypt(json.dumps(manifest).encode()))
print(f"{len(items)} images in {len(order)} folders")

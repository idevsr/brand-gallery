# brand-gallery
A private image gallery. Every image and the file list are encrypted (AES-GCM, key from PBKDF2-SHA256); the page decrypts them in the browser with the password.
Rebuild: `python build.py` (needs Pillow and cryptography) reads the source folder and the local password file, then re-encrypts.
Only `index.html`, `salt.json`, `manifest.bin` and `d/*.bin` are published. Nothing here is readable without the password.
Hosted with GitHub Pages from `main`.

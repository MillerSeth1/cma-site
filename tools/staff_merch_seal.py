"""Seal the staff merch page so the public HTML is ciphertext.

The access code is read from the STAFF_MERCH_CODE environment variable.
It is never written into the vault or printed by this module.
"""
from __future__ import annotations

import base64
import json
import os

VAULT_NAME = "staff_merch_vault.json"
KDF = "PBKDF2-SHA-256"
ITERATIONS = 210000


def vault_path(root):
    return os.path.join(root, "tools", VAULT_NAME)


def _b64(raw):
    return base64.b64encode(raw).decode("ascii")


def seal(html, code):
    """Return a JSON-ready dict. `code` is not stored."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes

    if not code or not code.strip():
        raise ValueError("STAFF_MERCH_CODE is empty")
    salt = os.urandom(16)
    iv = os.urandom(12)
    key = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=ITERATIONS,
    ).derive(code.strip().encode("utf-8"))
    ciphertext = AESGCM(key).encrypt(iv, html.encode("utf-8"), None)
    return {
        "kdf": KDF,
        "iterations": ITERATIONS,
        "salt": _b64(salt),
        "iv": _b64(iv),
        "ciphertext": _b64(ciphertext),
    }


def load_vault(root):
    with open(vault_path(root), encoding="utf-8") as fh:
        data = json.load(fh)
    keys = ("kdf", "iterations", "iv", "ciphertext", "wraps") if data.get("v") == 2 else ("kdf", "iterations", "salt", "iv", "ciphertext")
    for key in keys:
        if key not in data:
            raise ValueError(f"staff merch vault is missing {key}")
    return data


def write_vault(root, vault):
    path = vault_path(root)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(vault, fh, separators=(",", ":"))
        fh.write("\n")
    os.replace(tmp, path)

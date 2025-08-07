# auth.py

import hashlib

# Fungsi hashing password
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Daftar user dan password (sudah di-hash)
users = {
    "admin": hash_password("rahasia123"),
    "sandana": hash_password("megantara")
}

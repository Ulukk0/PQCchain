
import hashlib
import hmac
import secrets
import time


def hash_password(password):
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return salt.hex() + ":" + key.hex()


def verify_password(password, stored):
    salt_hex, key_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(key, bytes.fromhex(key_hex))


pw = "qwerty123"
print("Хэш 1:", hash_password(pw))
print("Хэш 2:", hash_password(pw))
stored = hash_password(pw)
print("Верный пароль:", verify_password("qwerty123", stored))
print("Неверный пароль:", verify_password("qwerty124", stored))

start = time.perf_counter()
for _ in range(100_000):
    hashlib.sha256(b"qwerty123").digest()
t_sha = time.perf_counter() - start

start = time.perf_counter()
hash_password(pw)
t_scrypt = time.perf_counter() - start

print(f"100000 раз SHA-256: {t_sha:.3f} с")
print(f"1 раз scrypt: {t_scrypt:.3f} с")
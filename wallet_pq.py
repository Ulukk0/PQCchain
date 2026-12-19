import hashlib
import json
from dilithium_py.ml_dsa import ML_DSA_44


def address_of(public_key: bytes) -> str:
    return hashlib.sha256(public_key).hexdigest()


class Wallet:
    def __init__(self):
        self.public_key, self.private_key = ML_DSA_44.keygen()

    def address(self) -> str:
        return address_of(self.public_key)

    def sign(self, message: dict) -> str:
        data = json.dumps(message, sort_keys=True).encode()
        return ML_DSA_44.sign(self.private_key, data).hex()


def verify(public_key: bytes, message: dict, signature_hex: str) -> bool:
    data = json.dumps(message, sort_keys=True).encode()
    try:
        return ML_DSA_44.verify(public_key, data, bytes.fromhex(signature_hex))
    except Exception:
        return False
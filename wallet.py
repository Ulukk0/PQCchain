import json
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.exceptions import InvalidSignature


class Wallet:
    def __init__(self):
        # secp256k1 - та же кривая, что в Bitcoin
        self.private_key = ec.generate_private_key(ec.SECP256K1())
        self.public_key = self.private_key.public_key()

    def address(self) -> str:
        """Публичный ключ в виде hex-строки - это наш 'адрес'."""
        raw = self.public_key.public_bytes(
            serialization.Encoding.X962,
            serialization.PublicFormat.UncompressedPoint,
        )
        return raw.hex()

    def sign(self, message: dict) -> str:
        data = json.dumps(message, sort_keys=True).encode()
        sig = self.private_key.sign(data, ec.ECDSA(hashes.SHA256()))
        return sig.hex()


def verify(address_hex: str, message: dict, signature_hex: str) -> bool:
    public_key = ec.EllipticCurvePublicKey.from_encoded_point(
        ec.SECP256K1(), bytes.fromhex(address_hex)
    )
    data = json.dumps(message, sort_keys=True).encode()
    try:
        public_key.verify(
            bytes.fromhex(signature_hex), data, ec.ECDSA(hashes.SHA256())
        )
        return True
    except InvalidSignature:
        return False


if __name__ == "__main__":
    alia = Wallet()
    bakyt = Wallet()

    tx = {"from": alia.address(), "to": bakyt.address(), "amount": 10}
    sig = alia.sign(tx)

    print("Подпись настоящая:", verify(alia.address(), tx, sig))

    tx["amount"] = 1000  # подделка суммы
    print("После подмены суммы:", verify(alia.address(), tx, sig))

    print("Чужой ключ:", verify(bakyt.address(), {**tx, "amount": 10}, sig))
import hashlib
import json

import wallet as ecdsa_mod
import wallet_pq as pq_mod


def hybrid_address(ec_pk_hex: str, pq_pk_hex: str) -> str:
    """Адрес = хеш от обоих публичных ключей."""
    return hashlib.sha256((ec_pk_hex + pq_pk_hex).encode()).hexdigest()


class HybridWallet:
    def __init__(self):
        self.ec = ecdsa_mod.Wallet()
        self.pq = pq_mod.Wallet()

    def pubkeys(self) -> dict:
        return {"ecdsa": self.ec.address(), "mldsa": self.pq.public_key.hex()}

    def address(self) -> str:
        pk = self.pubkeys()
        return hybrid_address(pk["ecdsa"], pk["mldsa"])

    def sign(self, message: dict) -> dict:
        return {"ecdsa": self.ec.sign(message), "mldsa": self.pq.sign(message)}


def verify_hybrid(address: str, message: dict, pubkeys: dict, sigs: dict) -> bool:
    # 1. ключи должны принадлежать адресу
    if hybrid_address(pubkeys["ecdsa"], pubkeys["mldsa"]) != address:
        return False
    # 2. ОБЕ подписи должны быть верны
    ok_ec = ecdsa_mod.verify(pubkeys["ecdsa"], message, sigs["ecdsa"])
    ok_pq = pq_mod.verify(bytes.fromhex(pubkeys["mldsa"]), message, sigs["mldsa"])
    return ok_ec and ok_pq


if __name__ == "__main__":
    victim, attacker, bakyt = HybridWallet(), HybridWallet(), HybridWallet()
    pks = victim.pubkeys()

    body = {"from": victim.address(), "to": bakyt.address(), "amount": 10}
    print("Честная подпись:", verify_hybrid(victim.address(), body, pks,
                                            victim.sign(body)))

    fake = {"from": victim.address(), "to": attacker.address(), "amount": 1000}

    # Атака 1: ECDSA сломан, у атакующего есть ECDSA-ключ жертвы
    forged = {"ecdsa": victim.ec.sign(fake), "mldsa": attacker.pq.sign(fake)}
    print("ECDSA сломан, ML-DSA цел:",
          verify_hybrid(victim.address(), fake, pks, forged))

    # Атака 2: ML-DSA сломан, у атакующего есть ML-DSA-ключ жертвы
    forged = {"ecdsa": attacker.ec.sign(fake), "mldsa": victim.pq.sign(fake)}
    print("ML-DSA сломан, ECDSA цел:",
          verify_hybrid(victim.address(), fake, pks, forged))

    # Атака 3: подмена ключей на свои при чужом адресе
    forged = attacker.sign(fake)
    print("Свои ключи под чужим адресом:",
          verify_hybrid(victim.address(), fake, attacker.pubkeys(), forged))

    # Для сравнения: чистый ECDSA при сломанном ECDSA
    print("Чистый ECDSA при сломанном ECDSA:",
          ecdsa_mod.verify(victim.ec.address(), fake, victim.ec.sign(fake)))

    size = len(json.dumps({"pubkeys": pks, "sigs": victim.sign(body)}).encode())
    print("\nРазмер ключей и подписей гибрида:", size, "байт")
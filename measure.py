import json

import wallet as ecdsa_mod
from hybrid import HybridWallet
from chain_migrate import make_tx


def size(obj) -> int:
    return len(json.dumps(obj).encode())


ec = ecdsa_mod.Wallet()
hy = HybridWallet()
dest = ec.address()

print("Публичный ключ ECDSA, байт:", len(ec.address()) // 2)
sigs = [len(ec.sign({"x": i})) // 2 for i in range(50)]
print("Подпись ECDSA, байт: от", min(sigs), "до", max(sigs))

print("Транзакция ECDSA в JSON:", size(make_tx(ec, dest, 10, 0)))
print("Транзакция гибридная в JSON:", size(make_tx(hy, dest, 10, 0)))

pks = hy.pubkeys()
sg = hy.sign({"x": 1})
print("Публичные ключи гибрида, байт:", sum(len(v) // 2 for v in pks.values()))
print("Подписи гибрида, байт:", sum(len(v) // 2 for v in sg.values()))
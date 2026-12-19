import hashlib
import secrets


def H(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def keygen():
    """256 пар секретов и их хеши."""
    sk = [[secrets.token_bytes(32), secrets.token_bytes(32)] for _ in range(256)]
    pk = [[H(sk[i][0]), H(sk[i][1])] for i in range(256)]
    return sk, pk


def bits_of(message: bytes):
    """256 бит хеша сообщения."""
    n = int.from_bytes(H(message), "big")
    return [(n >> (255 - i)) & 1 for i in range(256)]


def sign(sk, message: bytes):
    """Раскрываем по одному секрету из каждой пары."""
    return [sk[i][b] for i, b in enumerate(bits_of(message))]


def verify(pk, message: bytes, sig) -> bool:
    return all(H(sig[i]) == pk[i][b] for i, b in enumerate(bits_of(message)))


def forge(known, target: bytes):
    """Атака: пробуем собрать подпись из уже раскрытых секретов."""
    sig = []
    for i, b in enumerate(bits_of(target)):
        if (i, b) not in known:
            return None
        sig.append(known[(i, b)])
    return sig


if __name__ == "__main__":
    sk, pk = keygen()
    msg = "Алия -> Бакыт: 10".encode()
    sig = sign(sk, msg)

    print("Подпись настоящая:", verify(pk, msg, sig))
    print("Другое сообщение:", verify(pk, "Алия -> Бакыт: 1000".encode(), sig))
    print("Размер подписи:", sum(len(s) for s in sig), "байт")
    print("Размер публичного ключа:",
          sum(len(x) for pair in pk for x in pair), "байт")

    print("\n--- Что будет, если подписывать несколько раз одним ключом ---")
    target = "Алия -> Мошенник: 1000".encode()
    for k in (1, 2, 8, 16, 32):
        sk, pk = keygen()
        known = {}
        for j in range(k):
            m = f"сообщение {j}".encode()
            s = sign(sk, m)
            for i, b in enumerate(bits_of(m)):
                known[(i, b)] = s[i]
        forged = forge(known, target)
        ok = forged is not None and verify(pk, target, forged)
        print(f"Подписей перехвачено: {k:2d}  →  подделка удалась: {ok}")
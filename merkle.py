from lamport import keygen, sign as l_sign, verify as l_verify, H


def pk_bytes(pk) -> bytes:
    return b"".join(x for pair in pk for x in pair)


class MerkleSigner:
    def __init__(self, height=3):
        self.n = 2 ** height                       # сколько подписей доступно
        self.keys = [keygen() for _ in range(self.n)]
        leaves = [H(pk_bytes(pk)) for _, pk in self.keys]
        self.tree = [leaves]                       # уровни дерева снизу вверх
        level = leaves
        while len(level) > 1:
            level = [H(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
            self.tree.append(level)
        self.root = level[0]
        self.next = 0                              # номер следующего ключа

    def address(self) -> str:
        return self.root.hex()

    def sign(self, message: bytes) -> dict:
        if self.next >= self.n:
            raise RuntimeError("Ключи закончились, нужен новый адрес")
        i = self.next
        self.next += 1                             # ключ i больше не используем
        sk, pk = self.keys[i]
        sig = l_sign(sk, message)
        path, idx = [], i
        for level in self.tree[:-1]:               # собираем соседей до корня
            path.append(level[idx ^ 1])
            idx //= 2
        return {"index": i, "sig": sig, "pk": pk, "path": path}


def verify(address_hex: str, message: bytes, s: dict) -> bool:
    if not l_verify(s["pk"], message, s["sig"]):   # 1. подпись Лэмпорта
        return False
    node, idx = H(pk_bytes(s["pk"])), s["index"]
    for sibling in s["path"]:                      # 2. подъём к корню
        node = H(node + sibling) if idx % 2 == 0 else H(sibling + node)
        idx //= 2
    return node.hex() == address_hex


if __name__ == "__main__":
    alia = MerkleSigner(height=3)
    addr = alia.address()
    print("Адрес Алии:", addr[:32], "...")

    for k in range(5):
        msg = f"Алия -> Бакыт: {k + 1}".encode()
        s = alia.sign(msg)
        print(f"Подпись №{k} (ключ {s['index']}):", verify(addr, msg, s))

    msg = "Алия -> Бакыт: 100".encode()
    s = alia.sign(msg)
    print ("\nПодмена сообщения:", verify(addr, "Алия -> Мошенник: 100".encode(), s))

    s2 = dict(s, index=(s["index"] + 1) % 8)
    print("Подмена номера ключа:", verify(addr, msg, s2))

    mallory = MerkleSigner(height=3)
    print("Чужой адрес:", verify(mallory.address(), msg, s))

    size = len(s["sig"]) * 32 + len(pk_bytes(s["pk"])) + len(s["path"]) * 32
    print("\nРазмер подписи:", size, "байт")

    for _ in range(2):
        alia.sign("ещё".encode())                          # доводим до конца ключей
    try:
        alia.sign("лишняя".encode())
    except RuntimeError as e:
        print("Лимит:", e)
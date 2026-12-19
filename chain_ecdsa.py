import hashlib
import json
import time

from wallet import Wallet, verify


def sha256(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


class Block:
    def __init__(self, index, prev_hash, transactions, timestamp=None):
        self.index = index
        self.prev_hash = prev_hash
        self.transactions = transactions
        self.timestamp = timestamp if timestamp is not None else time.time()
        self.nonce = 0
        self.hash = self.compute_hash()

    def compute_hash(self) -> str:
        body = json.dumps(
            {
                "index": self.index,
                "prev_hash": self.prev_hash,
                "transactions": self.transactions,
                "timestamp": self.timestamp,
                "nonce": self.nonce,
            },
            sort_keys=True,
        )
        return sha256(body)

    def mine(self, difficulty):
        target = "0" * difficulty
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.compute_hash()


def tx_is_signed(tx: dict) -> bool:
    body = {"from": tx["from"], "to": tx["to"], "amount": tx["amount"]}
    return verify(tx["from"], body, tx["signature"])


class Blockchain:
    def __init__(self, difficulty=3):
        self.difficulty = difficulty
        self.chain = [Block(0, "0" * 64, [], timestamp=0)]
        self.pending = []

    def add_transaction(self, sender, receiver, amount, signature):
        tx = {"from": sender, "to": receiver, "amount": amount,
              "signature": signature}
        if not tx_is_signed(tx):
            raise ValueError("Неверная подпись, транзакция отклонена")
        self.pending.append(tx)

    def mine_block(self):
        last = self.chain[-1]
        block = Block(last.index + 1, last.hash, self.pending)
        block.mine(self.difficulty)
        self.chain.append(block)
        self.pending = []
        return block

    def is_valid(self) -> bool:
        for i in range(1, len(self.chain)):
            cur, prev = self.chain[i], self.chain[i - 1]
            if cur.hash != cur.compute_hash():
                return False
            if cur.prev_hash != prev.hash:
                return False
            if not cur.hash.startswith("0" * self.difficulty):
                return False
            for tx in cur.transactions:
                if not tx_is_signed(tx):
                    return False
        return True


def make_chain():
    """Свежая честная цепочка. Возвращаем и кошельки для тестов."""
    alia, bakyt, cholpon = Wallet(), Wallet(), Wallet()
    bc = Blockchain(difficulty=3)
    for src, dst, amount in [(alia, bakyt, 10), (bakyt, cholpon, 4)]:
        body = {"from": src.address(), "to": dst.address(), "amount": amount}
        bc.add_transaction(body["from"], body["to"], amount, src.sign(body))
        bc.mine_block()
    return bc, alia, bakyt


if __name__ == "__main__":
    # Тест 1: честная цепочка валидна
    bc, alia, bakyt = make_chain()
    assert bc.is_valid(), "Тест 1 провален"

    # Тест 2: подмена суммы ловится
    bc, alia, bakyt = make_chain()
    bc.chain[1].transactions[0]["amount"] = 1000
    assert not bc.is_valid(), "Тест 2 провален"

    # Тест 3: подмена prev_hash ловится
    bc, alia, bakyt = make_chain()
    bc.chain[2].prev_hash = "0" * 64
    assert not bc.is_valid(), "Тест 3 провален"

    # Тест 4: полная перепись цепочки с пересчётом хешей и майнингом
    bc, alia, bakyt = make_chain()
    bc.chain[1].transactions[0]["amount"] = 1000
    for i in range(1, len(bc.chain)):
        blk = bc.chain[i]
        blk.prev_hash = bc.chain[i - 1].hash
        blk.nonce = 0
        blk.hash = blk.compute_hash()
        blk.mine(bc.difficulty)
    assert not bc.is_valid(), "Тест 4 провален"

    # Тест 5: Бакыт подписывает перевод от имени Алии
    bc, alia, bakyt = make_chain()
    body = {"from": alia.address(), "to": bakyt.address(), "amount": 500}
    try:
        bc.add_transaction(body["from"], body["to"], 500, bakyt.sign(body))
        assert False, "Тест 5 провален: подделка принята"
    except ValueError:
        pass

    print("Все тесты пройдены")

    # Размер транзакции для сравнения с версией на ML-DSA
    bc, _, _ = make_chain()
    tx = bc.chain[1].transactions[0]
    print("Размер транзакции в JSON:", len(json.dumps(tx).encode()), "байт")
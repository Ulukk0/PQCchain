import hashlib
import json
import time

import wallet as ecdsa_mod
from hybrid import HybridWallet, verify_hybrid

SYSTEM = "SYSTEM" 
DEFAULT_CHAIN_ID = "pqchain-test" # источник начальных монет (только в генезисе)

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
    body = {"from": tx["from"], "to": tx["to"], "amount": tx["amount"],
            "seq": tx["seq"], "chain_id": tx.get("chain_id")}
    if tx["scheme"] == "ecdsa":
        return ecdsa_mod.verify(tx["from"], body, tx["signature"])
    if tx["scheme"] == "hybrid":
        return verify_hybrid(tx["from"], body, tx["pubkeys"], tx["signature"])
    return False


def make_tx(wallet, to_address, amount, seq, chain_id=DEFAULT_CHAIN_ID):
    scheme = "hybrid" if isinstance(wallet, HybridWallet) else "ecdsa"
    body = {"from": wallet.address(), "to": to_address,
            "amount": amount, "seq": seq, "chain_id": chain_id}
    tx = dict(body, scheme=scheme, signature=wallet.sign(body))
    if scheme == "hybrid":
        tx["pubkeys"] = wallet.pubkeys()
    return tx


class Blockchain:
    def __init__(self, allocations, difficulty=3, legacy_cutoff=None,
                 chain_id=DEFAULT_CHAIN_ID):
        self.difficulty = difficulty
        self.legacy_cutoff = legacy_cutoff
        self.chain_id = chain_id
        txs = [{"from": SYSTEM, "to": addr, "amount": amt, "seq": 0,
                "scheme": "system", "chain_id": chain_id}
               for addr, amt in allocations]
        genesis = Block(0, "0" * 64, txs, timestamp=0)
        self.chain = [genesis]
        self.genesis_hash = genesis.hash
        self.pending = []

    def legacy_allowed(self, block_index):
        return self.legacy_cutoff is None or block_index < self.legacy_cutoff
    
    def _all_txs(self, include_pending):
        for blk in self.chain:
            yield from blk.transactions
        if include_pending:
            yield from self.pending

    def balance(self, address, include_pending=False):
        total = 0
        for tx in self._all_txs(include_pending):
            if tx["to"] == address:
                total += tx["amount"]
            if tx["from"] == address:
                total -= tx["amount"]
        return total

    def next_seq(self, address):
        return sum(1 for tx in self._all_txs(True) if tx["from"] == address)

    def add_transaction(self, tx):
        if tx["from"] == SYSTEM or tx["amount"] <= 0:
            raise ValueError("Недопустимая транзакция")
        if tx.get("chain_id") != self.chain_id:
            raise ValueError("Транзакция для другой цепочки")
        if not tx_is_signed(tx):
            raise ValueError("Неверная подпись")
        if tx["scheme"] == "ecdsa" and not self.legacy_allowed(len(self.chain)):
            raise ValueError("ECDSA больше не принимается")
        if tx["seq"] != self.next_seq(tx["from"]):
            raise ValueError("Неверный seq (повтор транзакции?)")
        if self.balance(tx["from"], include_pending=True) < tx["amount"]:
            raise ValueError("Недостаточно средств")
        self.pending.append(tx)

    def mine_block(self):
        last = self.chain[-1]
        block = Block(last.index + 1, last.hash, self.pending)
        block.mine(self.difficulty)
        self.chain.append(block)
        self.pending = []
        return block

    def is_valid(self) -> bool:
        g = self.chain[0]
        if g.hash != self.genesis_hash or g.compute_hash() != self.genesis_hash:
            return False
        balances, seqs = {}, {}
        for tx in g.transactions:
            if tx.get("chain_id") != self.chain_id:
                    return False
            balances[tx["to"]] = balances.get(tx["to"], 0) + tx["amount"]
        for i in range(1, len(self.chain)):
            cur, prev = self.chain[i], self.chain[i - 1]
            if cur.hash != cur.compute_hash():
                return False
            if cur.prev_hash != prev.hash:
                return False
            if not cur.hash.startswith("0" * self.difficulty):
                return False
            for tx in cur.transactions:
                if tx["scheme"] == "ecdsa" and not self.legacy_allowed(i):
                    return False   # майнер не может протащить ECDSA после срока
                if not tx_is_signed(tx):
                    return False
                if tx["seq"] != seqs.get(tx["from"], 0):
                    return False
                if balances.get(tx["from"], 0) < tx["amount"]:
                    return False
                seqs[tx["from"]] = seqs.get(tx["from"], 0) + 1
                balances[tx["from"]] -= tx["amount"]
                balances[tx["to"]] = balances.get(tx["to"], 0) + tx["amount"]
        return True


def migrate(bc, old_wallet, new_wallet):
    """Переносит весь баланс со старого адреса на новый (подписывает старый ключ)."""
    amount = bc.balance(old_wallet.address(), include_pending=True)
    if amount <= 0:
        return None
    tx = make_tx(old_wallet, new_wallet.address(), amount,
                 bc.next_seq(old_wallet.address()))
    bc.add_transaction(tx)
    return tx


def rejected(bc, tx) -> bool:
    try:
        bc.add_transaction(tx)
        return False
    except ValueError:
        return True


if __name__ == "__main__":
    alia = ecdsa_mod.Wallet()
    bakyt = ecdsa_mod.Wallet()
    attacker = HybridWallet()
    bc = Blockchain([(alia.address(), 100), (bakyt.address(), 50)])

    # 1. Обычный перевод по-старому (ECDSA)
    bc.add_transaction(make_tx(alia, bakyt.address(), 10, bc.next_seq(alia.address())))
    bc.mine_block()
    assert bc.balance(alia.address()) == 90
    assert bc.balance(bakyt.address()) == 60
    assert bc.is_valid()
    print("1. Перевод ECDSA прошёл. Алия 90, Бакыт 60")

    # 2. Алия мигрирует на гибридный адрес
    alia_new = HybridWallet()
    migrate(bc, alia, alia_new)
    bc.mine_block()
    assert bc.balance(alia.address()) == 0
    assert bc.balance(alia_new.address()) == 90
    assert bc.is_valid()
    print("2. Алия перенесла 90 на гибридный адрес")

    # 3. Атакующий сломал ECDSA Алии: берёт деньги со СТАРОГО адреса
    t = make_tx(alia, attacker.address(), 90, bc.next_seq(alia.address()))
    assert rejected(bc, t)
    print("3. Кража со старого адреса Алии: отклонена (там уже пусто)")

        # 4. То же, но против НОВОГО адреса: известен только ECDSA-ключ
    body = {"from": alia_new.address(), "to": attacker.address(),
            "amount": 90, "seq": bc.next_seq(alia_new.address()),
            "chain_id": bc.chain_id}
    forged = dict(body, scheme="hybrid", pubkeys=alia_new.pubkeys(),
                  signature={"ecdsa": alia_new.ec.sign(body),
                             "mldsa": attacker.pq.sign(body)})
    assert rejected(bc, forged)
    print("4. Кража с гибридного адреса Алии: отклонена")

    # 5. Бакыт не мигрировал: тот же взлом ECDSA позволяет украсть всё
    stolen = make_tx(bakyt, attacker.address(), 60, bc.next_seq(bakyt.address()))
    bc.add_transaction(stolen)
    bc.mine_block()
    print("5. Бакыт не мигрировал. Баланс Бакыта:", bc.balance(bakyt.address()),
          "| у атакующего:", bc.balance(attacker.address()))

    # 6. Повтор уже проведённой транзакции
    assert rejected(bc, stolen)
    print("6. Повтор транзакции: отклонён")

    assert bc.is_valid()
    print("\nЦепочка валидна")
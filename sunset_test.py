import wallet as ecdsa_mod
from hybrid import HybridWallet
from chain_migrate import Blockchain, make_tx, migrate, rejected

alia, bakyt = ecdsa_mod.Wallet(), ecdsa_mod.Wallet()
attacker = HybridWallet()
bc = Blockchain([(alia.address(), 100), (bakyt.address(), 50)], legacy_cutoff=3)

# Блок 1: Алия мигрирует на гибридный адрес
alia_new = HybridWallet()
migrate(bc, alia, alia_new)
bc.mine_block()
print("1. Алия мигрировала. Баланс нового адреса:", bc.balance(alia_new.address()))

# Блок 2: последний блок, где ECDSA ещё разрешён. Бакыт платит по-старому
bc.add_transaction(make_tx(bakyt, alia_new.address(), 5, bc.next_seq(bakyt.address())))
bc.mine_block()
print("2. Бакыт перевёл 5 по ECDSA. Его баланс:", bc.balance(bakyt.address()))

# С блока 3 ECDSA запрещён
t = make_tx(bakyt, attacker.address(), 10, bc.next_seq(bakyt.address()))
assert rejected(bc, t)
print("3. ECDSA-транзакция после срока: отклонена (в том числе у вора)")

try:
    migrate(bc, bakyt, HybridWallet())
    assert False, "миграция после срока прошла"
except ValueError:
    print("4. Бакыт опоздал: мигрировать уже нельзя, 45 монет заморожены")

# Гибридные транзакции работают как обычно
bc.add_transaction(make_tx(alia_new, bakyt.address(), 10, bc.next_seq(alia_new.address())))
bc.mine_block()
assert bc.is_valid()
print("5. Гибридный перевод прошёл, цепочка валидна")

# Злонамеренный майнер протаскивает ECDSA в обход очереди
bc.pending.append(make_tx(bakyt, attacker.address(), 10, bc.next_seq(bakyt.address())))
bc.mine_block()
assert not bc.is_valid()
print("6. Блок с ECDSA после срока: цепочка признана невалидной")
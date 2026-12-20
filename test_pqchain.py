import pytest
import json
import wallet as ecdsa_mod
from hybrid import HybridWallet
from chain_migrate import Blockchain, make_tx, migrate, rejected


def new_chain(cutoff=None):
    alia, bakyt = ecdsa_mod.Wallet(), ecdsa_mod.Wallet()
    bc = Blockchain([(alia.address(), 100), (bakyt.address(), 50)],
                    legacy_cutoff=cutoff)
    return bc, alia, bakyt


def test_ecdsa_transfer():
    bc, alia, bakyt = new_chain()
    bc.add_transaction(make_tx(alia, bakyt.address(), 10, bc.next_seq(alia.address())))
    bc.mine_block()
    assert bc.balance(alia.address()) == 90
    assert bc.balance(bakyt.address()) == 60
    assert bc.is_valid()


def test_overspend_rejected():
    bc, alia, bakyt = new_chain()
    assert rejected(bc, make_tx(alia, bakyt.address(), 101, 0))


def test_replay_rejected():
    bc, alia, bakyt = new_chain()
    tx = make_tx(alia, bakyt.address(), 10, 0)
    bc.add_transaction(tx)
    bc.mine_block()
    assert rejected(bc, tx)


def test_tampered_amount_rejected():
    bc, alia, bakyt = new_chain()
    tx = make_tx(alia, bakyt.address(), 10, 0)
    tx["amount"] = 90
    assert rejected(bc, tx)


def test_migration_moves_balance():
    bc, alia, _ = new_chain()
    alia_new = HybridWallet()
    migrate(bc, alia, alia_new)
    bc.mine_block()
    assert bc.balance(alia.address()) == 0
    assert bc.balance(alia_new.address()) == 100
    assert bc.is_valid()


def test_hybrid_needs_both_signatures():
    bc, alia, _ = new_chain()
    victim, attacker = HybridWallet(), HybridWallet()
    migrate(bc, alia, victim)
    bc.mine_block()
    body = {"from": victim.address(), "to": attacker.address(),
            "amount": 50, "seq": 0, "chain_id": bc.chain_id}
    forged = dict(body, scheme="hybrid", pubkeys=victim.pubkeys(),
                  signature={"ecdsa": victim.ec.sign(body),
                             "mldsa": attacker.pq.sign(body)})
    assert rejected(bc, forged)


def test_sunset_freezes_ecdsa():
    bc, alia, bakyt = new_chain(cutoff=2)
    bc.add_transaction(make_tx(alia, bakyt.address(), 1, 0))
    bc.mine_block()                                    # блок 1: ещё можно
    assert rejected(bc, make_tx(bakyt, alia.address(), 1, 0))
    with pytest.raises(ValueError):
        migrate(bc, bakyt, HybridWallet())


def test_miner_cannot_sneak_ecdsa_after_cutoff():
    bc, alia, bakyt = new_chain(cutoff=1)
    bc.pending.append(make_tx(alia, bakyt.address(), 1, 0))  # в обход очереди
    bc.mine_block()
    assert not bc.is_valid()

def test_private_keys_not_in_chain():
    bc, alia, _ = new_chain()
    alia_new = HybridWallet()
    migrate(bc, alia, alia_new)
    bc.mine_block()
    chain_data = json.dumps([b.transactions for b in bc.chain])
    secrets = [
        alia_new.pq.private_key.hex(),
        format(alia_new.ec.private_key.private_numbers().private_value, "x"),
        format(alia.private_key.private_numbers().private_value, "x"),
    ]
    for s in secrets:
        assert s not in chain_data

def test_negative_amount_rejected():
    bc, alia, bakyt = new_chain()
    assert rejected(bc, make_tx(alia, bakyt.address(), -10, 0))

def test_tampered_block_detected():
    bc, alia, bakyt = new_chain()
    bc.add_transaction(make_tx(alia, bakyt.address(), 10, 0))
    bc.mine_block()                                   # теперь chain[1] существует
    bc.chain[1].transactions[0]["amount"] = 1000
    assert not bc.is_valid()

def test_zero_amount_rejected():
    bc, alia, bakyt = new_chain()
    assert rejected(bc, make_tx(alia, bakyt.address(), 0, 0))   

def test_cross_chain_replay_rejected():
    alia, bakyt = ecdsa_mod.Wallet(), ecdsa_mod.Wallet()
    alloc = [(alia.address(), 100), (bakyt.address(), 50)]
    main = Blockchain(alloc, chain_id="main")
    fork = Blockchain(alloc, chain_id="fork")
    tx = make_tx(alia, bakyt.address(), 10, 0, chain_id="main")
    main.add_transaction(tx)          # в своей цепочке проходит
    assert rejected(fork, tx)         # в чужой отклоняется


def test_chain_id_cannot_be_rewritten():
    alia, bakyt = ecdsa_mod.Wallet(), ecdsa_mod.Wallet()
    alloc = [(alia.address(), 100), (bakyt.address(), 50)]
    fork = Blockchain(alloc, chain_id="fork")
    tx = make_tx(alia, bakyt.address(), 10, 0, chain_id="main")
    tx["chain_id"] = "fork"           # атакующий переписывает поле
    assert rejected(fork, tx)         # подпись больше не подходит

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.transaction import Transaction, TransactionOutput, TransactionInput
from core.utxo_set import UTXOSet
from core.crypto_utils import verify_signature


def _setup_utxo_con_fondos(wallet: Wallet, amount: float) -> UTXOSet:
    """Helper: crea un UTXOSet con un UTXO inicial para una wallet."""
    utxo_set = UTXOSet()
    output = TransactionOutput(
        address=wallet.address,
        amount=amount,
        tx_id="genesis_tx",
        index=0,
    )
    utxo_set.add_utxo(output)
    return utxo_set


def test_balance_derivado_de_utxos():
    wallet = Wallet.create("Alice")
    utxo_set = _setup_utxo_con_fondos(wallet, 100.0)
    balance = utxo_set.get_balance(wallet.address)
    assert balance == 100.0
    print(f"  Balance derivado: {balance}")


def test_crear_transaccion_con_cambio():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    utxo_set = _setup_utxo_con_fondos(alice, 100.0)

    tx = Transaction.create(
        sender_wallet=alice,
        recipient_address=bob.address,
        amount=30.0,
        fee=1.0,
        utxo_set=utxo_set,
    )

    amounts = {o.address: o.amount for o in tx.outputs}
    assert amounts[bob.address] == 30.0
    assert amounts[alice.address] == 69.0   # 100 - 30 - 1
    assert tx.fee == 1.0
    print(f"  Bob recibe:   {amounts[bob.address]}")
    print(f"  Alice cambio: {amounts[alice.address]}")
    print(f"  Fee:          {tx.fee}")


def test_inputs_firmados():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    utxo_set = _setup_utxo_con_fondos(alice, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 1.0, utxo_set)

    for inp in tx.inputs:
        assert len(inp.signature) > 0
        resultado = verify_signature(
            alice.public_key_hex,
            inp.signature,
            tx._signable_data()
        )
        assert resultado is True
    print(f"  {len(tx.inputs)} inputs firmados y verificados")


def test_fondos_insuficientes_lanza_error():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    utxo_set = _setup_utxo_con_fondos(alice, 10.0)

    try:
        Transaction.create(alice, bob.address, 50.0, 1.0, utxo_set)
        assert False, "Debería haber lanzado ValueError"
    except ValueError as e:
        print(f"  Error capturado correctamente: {e}")


def test_apply_transaction_actualiza_utxos():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    utxo_set = _setup_utxo_con_fondos(alice, 100.0)

    tx = Transaction.create(alice, bob.address, 40.0, 2.0, utxo_set)
    utxo_set.apply_transaction(tx)

    assert utxo_set.get_balance(alice.address) == 58.0   # 100 - 40 - 2
    assert utxo_set.get_balance(bob.address) == 40.0
    print(f"  Alice post-tx: {utxo_set.get_balance(alice.address)}")
    print(f"  Bob post-tx:   {utxo_set.get_balance(bob.address)}")

def test_double_spend_detectado():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    carol = Wallet.create("Carol")
    utxo_set = _setup_utxo_con_fondos(alice, 100.0)

    # Construimos tx1 ANTES de aplicarla al UTXOSet
    tx1 = Transaction.create(alice, bob.address, 40.0, 1.0, utxo_set)

    # Construimos tx2 usando los MISMOS UTXOs (antes de aplicar tx1)
    # Esto simula el intento de gastar el mismo UTXO dos veces
    tx2 = Transaction.create(alice, carol.address, 40.0, 1.0, utxo_set)

    # Aplicamos tx1 — consume el UTXO original
    utxo_set.apply_transaction(tx1)

    # Intentar aplicar tx2 debe fallar porque el UTXO ya fue gastado
    try:
        utxo_set.apply_transaction(tx2)
        assert False, "Debería haber fallado: UTXO ya gastado"
    except KeyError as e:
        print(f"  Double-spend bloqueado: {type(e).__name__} — {e}")

def test_coinbase_crea_utxo_sin_inputs():
    miner = Wallet.create("Miner")
    tx = Transaction.create_coinbase(
        miner_address=miner.address,
        reward=50.0,
        block_height=0,
    )
    assert tx.is_coinbase is True
    assert len(tx.inputs) == 0
    assert tx.outputs[0].amount == 50.0
    assert tx.outputs[0].address == miner.address
    print(f"  Coinbase reward: {tx.outputs[0].amount} a {miner.address[:12]}...")


def test_serializacion_transaccion():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    utxo_set = _setup_utxo_con_fondos(alice, 80.0)

    tx = Transaction.create(alice, bob.address, 30.0, 1.0, utxo_set)
    d = tx.to_dict()
    tx2 = Transaction.from_dict(d)

    assert tx2.tx_id == tx.tx_id
    assert tx2.fee == tx.fee
    assert len(tx2.outputs) == len(tx.outputs)
    print(f"  Serialización/deserialización: OK")


if __name__ == "__main__":
    tests = [
        test_balance_derivado_de_utxos,
        test_crear_transaccion_con_cambio,
        test_inputs_firmados,
        test_fondos_insuficientes_lanza_error,
        test_apply_transaction_actualiza_utxos,
        test_double_spend_detectado,
        test_coinbase_crea_utxo_sin_inputs,
        test_serializacion_transaccion,
    ]

    print("\n=== Tests transaction + utxo_set ===\n")
    passed = 0
    for test in tests:
        try:
            print(f"[TEST] {test.__name__}")
            test()
            print(f"  PASSED\n")
            passed += 1
        except AssertionError as e:
            print(f"  FAILED: {e}\n")
        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}\n")

    print(f"=== {passed}/{len(tests)} tests pasaron ===\n")
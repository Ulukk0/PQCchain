from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector


def oracle(qc, target):
    """Переворачивает знак у состояния target (строка вроде '11')."""
    # Qiskit нумерует биты справа налево, поэтому разворачиваем строку
    bits = target[::-1]
    for i, b in enumerate(bits):
        if b == "0":
            qc.x(i)        # временно превращаем нужное состояние в 11
    qc.cz(0, 1)            # переворот знака у состояния 11
    for i, b in enumerate(bits):
        if b == "0":
            qc.x(i)        # возвращаем всё как было


def diffuser(qc):
    """Отражение относительно среднего значения."""
    qc.h([0, 1])
    qc.x([0, 1])
    qc.cz(0, 1)
    qc.x([0, 1])
    qc.h([0, 1])


def grover(target, iterations=1):
    qc = QuantumCircuit(2)
    qc.h([0, 1])                       # шаг 1: суперпозиция
    for _ in range(iterations):
        oracle(qc, target)             # шаг 2: оракул
        diffuser(qc)                   # шаг 3: диффузор
    return Statevector.from_instruction(qc).probabilities_dict()


if __name__ == "__main__":
    print("Без Гровера (только суперпозиция):", grover("11", iterations=0))
    print("Ищем 11, 1 итерация:", grover("11", iterations=1))
    print("Ищем 01, 1 итерация:", grover("01", iterations=1))
    print("Ищем 11, 2 итерации:", grover("11", iterations=2))
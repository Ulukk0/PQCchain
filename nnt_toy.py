import random

Q = 17       # модуль
N = 4        # работаем в Z_17[x]/(x^4 + 1)
ZETA = 2     # порядок 8 по модулю 17: 2^4 = -1, 2^8 = 1
ROOTS = [pow(ZETA, 2 * i + 1, Q) for i in range(N)]   # корни x^4 + 1


def schoolbook(a, b):
    """Умножение в лоб, потом сворачиваем по правилу x^N = -1."""
    res = [0] * N
    for i in range(N):
        for j in range(N):
            k = i + j
            if k < N:
                res[k] = (res[k] + a[i] * b[j]) % Q
            else:
                res[k - N] = (res[k - N] - a[i] * b[j]) % Q
    return res


def ntt(a):
    """Значения многочлена в каждом корне x^N + 1."""
    return [sum(a[j] * pow(r, j, Q) for j in range(N)) % Q for r in ROOTS]


def intt(A):
    """Обратно: из значений восстанавливаем коэффициенты."""
    n_inv = pow(N, -1, Q)
    return [n_inv * sum(A[i] * pow(ROOTS[i], -k, Q) for i in range(N)) % Q
            for k in range(N)]


def multiply_via_ntt(a, b):
    A, B = ntt(a), ntt(b)
    C = [(x * y) % Q for x, y in zip(A, B)]    # попарное умножение
    return intt(C)


if __name__ == "__main__":
    print("Корни x^4 + 1 по модулю 17:", ROOTS)
    for r in ROOTS:
        assert pow(r, N, Q) == Q - 1           # r^4 = -1

    a = [1, 2, 3, 4]
    b = [5, 6, 7, 8]
    print("Обычное умножение:", schoolbook(a, b))
    print("Через NTT:        ", multiply_via_ntt(a, b))

    assert intt(ntt(a)) == a                   # туда и обратно
    for _ in range(1000):
        x = [random.randrange(Q) for _ in range(N)]
        y = [random.randrange(Q) for _ in range(N)]
        assert multiply_via_ntt(x, y) == schoolbook(x, y)
    print("1000 случайных пар: результаты совпали")
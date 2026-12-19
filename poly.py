"""День 2. Модульная арифметика и многочлены для ML-KEM.

Работаем в кольце Z_q[x]/(x^256 + 1), где q = 3329.
Многочлен хранится как список из 256 коэффициентов: a[i] - коэффициент при x^i.
Главное правило кольца: x^256 = -1 (поэтому, выходя за степень 255,
коэффициент возвращается в начало со сменой знака).

Ваша задача: заменить каждое `raise NotImplementedError` своим кодом.
Проверка: python test_poly.py
"""

Q = 3329
N = 256


def mod_inv(a, q=Q):
    a %= q
    if a == 0:
        raise ValueError("обратного элемента нет")
    r0, r1 = q, a
    t0, t1 = 0, 1
    while r1 != 0:
        k = r0 // r1
        r0, r1 = r1, r0 - k * r1
        t0, t1 = t1, t0 - k * t1
    return t0 % q

def poly_add(a, b):
    return [(x + y) % Q for x, y in zip(a, b)]


def poly_sub(a, b):
    return [(x - y) % Q for x, y in zip(a, b)]


def centered(x, q=Q):
    r = x % q
    if r > q // 2:
        r -= q
    return r

def poly_mul(a, b):
    c = [0] * N
    for i in range(N):
        for j in range(N):
            k = i + j
            if k < N:
                c[k] += a[i] * b[j]
            else:
                c[k - N] -= a[i] * b[j]
    return [x % Q for x in c]

def zero_poly() -> list[int]:
    """Нулевой многочлен из N нулей (уже готово, можно использовать)."""
    return [0] * N


def one_poly() -> list[int]:
    """Многочлен 1 (уже готово, можно использовать)."""
    p = zero_poly()
    p[0] = 1
    return p
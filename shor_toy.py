from math import gcd


def find_period(a, N):
    """Наименьшее r, при котором a^r mod N == 1 (перебором)."""
    x, r = a % N, 1
    while x != 1:
        x = (x * a) % N
        r += 1
    return r


def factor_with_a(N, a):
    """Одна попытка разложить N с выбранным a. Возвращает (p, q, r) или None."""
    g = gcd(a, N)
    if g != 1:
        return g, N // g, 0           # нам повезло, нашли делитель сразу
    r = find_period(a, N)
    if r % 2 == 1:
        return None                   # нечётный период, берём другое a
    x = pow(a, r // 2, N)
    if x == N - 1:
        return None                   # a^(r/2) = -1, берём другое a
    return gcd(x - 1, N), gcd(x + 1, N), r


def factor(N):
    for a in range(2, N):
        res = factor_with_a(N, a)
        if res:
            p, q, r = res
            print(f"N={N}: a={a}, период r={r}  →  {N} = {p} · {q}")
            return
    print(f"N={N}: делителей не найдено (возможно, простое)")


if __name__ == "__main__":
    for N in (15, 21, 35, 143):
        factor(N)
    print()
    print("Период для a=7, N=15:", find_period(7, 15))
    print("Период для a=2, N=15:", find_period(2, 15))
    print(factor(1073))
"""Проверки для poly.py. Запуск: python test_poly.py"""
import random

import poly
from poly import Q, N


def rand_poly(rng):
    return [rng.randrange(Q) for _ in range(N)]


def test_mod_inv_all():
    for a in range(1, Q):
        inv = poly.mod_inv(a)
        assert 0 <= inv < Q, f"обратный к {a} вне диапазона: {inv}"
        assert (a * inv) % Q == 1, f"{a} * {inv} % {Q} != 1"


def test_mod_inv_negative_and_big():
    assert (poly.mod_inv(-1) * -1) % Q == 1
    assert (poly.mod_inv(Q + 5) * 5) % Q == 1


def test_mod_inv_zero():
    for bad in (0, Q, 2 * Q):
        try:
            poly.mod_inv(bad)
        except ValueError:
            continue
        raise AssertionError(f"mod_inv({bad}) должен поднимать ValueError")


def test_centered():
    assert poly.centered(0) == 0
    assert poly.centered(1664) == 1664
    assert poly.centered(1665) == -1664
    assert poly.centered(3328) == -1
    assert poly.centered(-1) == -1
    assert poly.centered(Q + 7) == 7
    for x in range(0, 3 * Q, 7):
        c = poly.centered(x)
        assert -1664 <= c <= 1664, f"centered({x}) = {c} вне диапазона"
        assert (c - x) % Q == 0, f"centered({x}) = {c} не сравнимо с {x} по модулю {Q}"


def test_add_sub():
    rng = random.Random(1)
    a, b = rand_poly(rng), rand_poly(rng)
    s = poly.poly_add(a, b)
    assert len(s) == N and all(0 <= c < Q for c in s), "add: длина или диапазон"
    assert poly.poly_sub(s, b) == a, "(a + b) - b должно быть a"
    assert poly.poly_sub(a, a) == poly.zero_poly(), "a - a должно быть 0"
    assert poly.poly_add(a, poly.zero_poly()) == a, "a + 0 должно быть a"


def test_mul_identity_and_zero():
    rng = random.Random(2)
    a = rand_poly(rng)
    assert poly.poly_mul(a, poly.one_poly()) == a, "a * 1 должно быть a"
    assert poly.poly_mul(a, poly.zero_poly()) == poly.zero_poly(), "a * 0 должно быть 0"


def test_x_power_wraps_with_minus():
    # x * x^255 = x^256 = -1
    x = poly.zero_poly()
    x[1] = 1
    x255 = poly.zero_poly()
    x255[255] = 1
    expected = poly.zero_poly()
    expected[0] = Q - 1
    assert poly.poly_mul(x, x255) == expected, "x * x^255 должно быть -1 (т.е. Q-1 в нулевом коэффициенте)"


def test_mul_commutative_distributive():
    rng = random.Random(3)
    a, b, c = rand_poly(rng), rand_poly(rng), rand_poly(rng)
    assert poly.poly_mul(a, b) == poly.poly_mul(b, a), "a*b должно равняться b*a"
    left = poly.poly_mul(a, poly.poly_add(b, c))
    right = poly.poly_add(poly.poly_mul(a, b), poly.poly_mul(a, c))
    assert left == right, "a*(b+c) должно равняться a*b + a*c"


def test_mul_associative():
    rng = random.Random(4)
    a, b, c = rand_poly(rng), rand_poly(rng), rand_poly(rng)
    assert poly.poly_mul(poly.poly_mul(a, b), c) == poly.poly_mul(a, poly.poly_mul(b, c))


def test_root_of_unity_fact():
    # Не зависит от вашего кода: факт, на котором потом построим NTT.
    # 17 - примитивный корень 256-й степени из единицы по модулю 3329.
    assert pow(17, 256, Q) == 1
    assert pow(17, 128, Q) == Q - 1


TESTS = [
    test_mod_inv_all,
    test_mod_inv_negative_and_big,
    test_mod_inv_zero,
    test_centered,
    test_add_sub,
    test_mul_identity_and_zero,
    test_x_power_wraps_with_minus,
    test_mul_commutative_distributive,
    test_mul_associative,
    test_root_of_unity_fact,
]


def main():
    passed = 0
    for t in TESTS:
        try:
            t()
        except NotImplementedError:
            print(f"[ ] {t.__name__}: пока не реализовано")
        except AssertionError as e:
            print(f"[FAIL] {t.__name__}: {e}")
        else:
            print(f"[ OK ] {t.__name__}")
            passed += 1
    print(f"\nПройдено {passed} из {len(TESTS)}")


if __name__ == "__main__":
    main()
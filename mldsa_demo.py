import time
from dilithium_py.ml_dsa import ML_DSA_44

msg = "Алия -> Бакыт: 10".encode()

t = time.time()
pk, sk = ML_DSA_44.keygen()
print(f"Ключи созданы за {time.time() - t:.3f} с")

t = time.time()
sig = ML_DSA_44.sign(sk, msg)
print(f"Подпись создана за {time.time() - t:.3f} с")

t = time.time()
ok = ML_DSA_44.verify(pk, msg, sig)
print(f"Проверка за {time.time() - t:.3f} с")

print("\nПодпись настоящая:", ok)
print("Подмена сообщения:", ML_DSA_44.verify(pk, "Алия -> Мошенник: 10".encode(), sig))

# Много подписей одним ключом, без ограничений
sigs = [ML_DSA_44.sign(sk, f"сообщение {i}".encode()) for i in range(20)]
print("20 подписей одним ключом, все верны:",
      all(ML_DSA_44.verify(pk, f"сообщение {i}".encode(), s)
          for i, s in enumerate(sigs)))

print("\n--- Размеры в байтах ---")
print(f"Публичный ключ: {len(pk)}")
print(f"Приватный ключ: {len(sk)}")
print(f"Подпись:        {len(sig)}")
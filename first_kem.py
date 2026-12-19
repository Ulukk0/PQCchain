from kyber_py.ml_kem import ML_KEM_768

ek, dk = ML_KEM_768.keygen()
key_bob, ciphertext = ML_KEM_768.encaps(ek)
key_alice = ML_KEM_768.decaps(dk, ciphertext)

print("Секреты совпадают:", key_alice == key_bob)
print("Размер открытого ключа:", len(ek))
print("Размер шифртекста:", len(ciphertext))
print("Размер общего секрета:", len(key_alice))
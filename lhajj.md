# CTF Write-Up — Padding Oracle Attack

**Challenge Name:** Lhajj 
**Category:** Cryptography  
**Difficulty:** Medium   
**Team:** 5T4F1T

---

## Description

> *Lhajj is guarding the flag. The team told us he's honorable — but also vulnerable. Figure out why.*

We are given a remote server accessible via `nc`. No source code is provided during the CTF. Our only interaction with the server is through its menu.

---

## Reconnaissance

Upon connecting to the server, we are greeted with the following menu:

```
=== Merhba bik 3nd Lhajj achbghiti? ===
1) ciphertext
2) jrb ciphertext (hex)
>
```

- **Option 1** returns a ciphertext (hex-encoded) that encrypts our data alongside the flag.
- **Option 2** acts as a decryption oracle — it accepts a hex-encoded ciphertext and responds with either `OK` or `ERROR`.

The critical observation here is what **Option 2** actually reveals: it tells us whether the padding of the decrypted ciphertext is **valid or not**. This is the classic definition of a **Padding Oracle**.

---

## Vulnerability Analysis

The server uses **AES-256-CBC** with PKCS#7 padding. The decryption endpoint does the following:

1. Decrypts the submitted ciphertext.
2. Attempts to **unpad** the result.
3. Returns `OK` if padding is valid, `ERROR` otherwise.

This behavior leaks one bit of information per query: *"Is the padding correct?"*

In CBC mode, each plaintext block is computed as:

```
P[i] = Decrypt(C[i]) XOR C[i-1]
```

By manipulating `C[i-1]` (the previous ciphertext block), we can control the XOR applied to the raw decryption output. This allows us to brute-force each byte of the intermediate decryption values — and from those, recover the plaintext — **without ever knowing the key**.

This attack is known as the **Padding Oracle Attack**, first described by Serge Vaudenay in 2002.

---

## Exploitation

### Step 1 — Obtain the Target Ciphertext

We connect and select **Option 1** to retrieve the ciphertext that contains the flag:

```
Ciphertext (hex):
7edbb97c584f5430f003ad611f64213dcb7d07234deef1dd32a4bcd2720bba1759a1fce05f5225502a98dadc9f7e0a7226db4ba88a74a2a8ecf939f261c8f757d48e790f215c9a16599307a808a3f8bbaf371439cfb7e01f754a826949fa961f03d7fae2b11a92e9dc6529ba799fd5a1
```

The ciphertext layout is: `IV (16 bytes) || Encrypted Blocks`.

### Step 2 — Identify the Oracle

We confirmed the oracle by manually submitting crafted ciphertexts via **Option 2** and observing the `OK` / `ERROR` responses.

### Step 3 — Automate the Attack

We wrote an exploit script (`payload.py`) that:

1. Splits the ciphertext into 16-byte blocks.
2. For each block `C[i]`, iterates over every byte position from right to left (position 15 → 0).
3. Crafts a fake previous block and brute-forces all 256 possible byte values.
4. When the oracle returns `OK`, it reveals the **intermediate byte** via:

```
intermediate[pos] = guess XOR pad_value
plaintext[pos]    = intermediate[pos] XOR C[i-1][pos]
```

5. Repeats until all blocks are decrypted.

```python
def decrypt_block(prev_block: bytes, block: bytes) -> bytes:
    intermediate = bytearray(16)
    plaintext    = bytearray(16)

    for pos in range(15, -1, -1):
        pad  = 16 - pos
        fake = bytearray(16)

        for i in range(pos + 1, 16):
            fake[i] = intermediate[i] ^ pad

        for guess in range(256):
            fake[pos] = guess
            if oracle(bytes(fake) + block):
                intermediate[pos] = guess ^ pad
                plaintext[pos]    = intermediate[pos] ^ prev_block[pos]
                break

    return plaintext
```

### Step 4 — Recover the Flag

After running the exploit against all ciphertext blocks and removing the PKCS#7 padding, the plaintext was recovered:

```
user=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA&flag=GCDxJIT{L74jj_7hLL4_F1k_hhhh_80uK16709f86}
```

**Flag:**

```
GCDxJIT{L74jj_7hLL4_F1k_hhhh_80uK16709f86}
```

---

## Root Cause

The vulnerability stems from the server **leaking padding validity** through distinct error responses. The fix is straightforward: never expose whether a padding error occurred. A secure implementation should:

- Return a **uniform error** for all decryption failures (both bad padding and bad MAC).
- Preferably, use an **authenticated encryption** mode such as **AES-GCM**, which provides both confidentiality and integrity without being susceptible to padding oracle attacks.

---

## Key Takeaways

| Property        | Value                        |
|-----------------|------------------------------|
| Algorithm       | AES-256-CBC                  |
| Padding Scheme  | PKCS#7                       |
| Attack Type     | Padding Oracle               |
| Queries Needed  | ~256 × 16 × (block count)    |
| Fix             | Use AES-GCM or MAC-then-Encrypt with constant-time comparison |

---

## Tools Used

- Python 3
- `pycryptodome` library
- Netcat (`nc`)

---

*Write-up by **5T4F1T-80uKNH6H4** — GCDxJIT CTF*

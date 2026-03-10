from Cryptodome.Cipher import AES
from Cryptodome.Util.Padding import pad, unpad
import os
import socket

HOST = "0.0.0.0"
PORT = 4444
BLOCK_SIZE = 16


class PaddingOracleServer:
    def __init__(self):
        self.key = os.urandom(32)  # AES-256
        self.flag = b"GCDxJIT{L74jj_7hLL4_F1k_hhhh_80uK16709f86}"

    def encrypt(self, user_data: bytes) -> bytes:
        iv = os.urandom(BLOCK_SIZE)
        data = b"user=" + user_data + b"&flag=" + self.flag
        cipher = AES.new(self.key, AES.MODE_CBC, iv)
        return iv + cipher.encrypt(pad(data, BLOCK_SIZE))

    def decrypt(self, payload: bytes) -> bool:
        try:
            iv = payload[:BLOCK_SIZE]
            ct = payload[BLOCK_SIZE:]
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            pt = cipher.decrypt(ct)
            unpad(pt, BLOCK_SIZE)
            return True
        except:
            return False


def handle_client(conn, srv: PaddingOracleServer):
    conn.sendall(
        b"=== Merhba bik 3nd Lhajj achbghiti? ===\n"
        b"1) ciphertext\n"
        b"2) jrb ciphertext (hex)\n"
        b"> "
    )

    cmd = conn.recv(1024).strip()

    # Option 1: give ciphertext to attack
    if cmd == b"1":
        # IMPORTANT: force multiple blocks
        user_input = b"A" * 32
        ct = srv.encrypt(user_input)
        conn.sendall(b"Ciphertext (hex):\n")
        conn.sendall(ct.hex().encode() + b"\n")

    # Option 2: oracle
    elif cmd == b"2":
        conn.sendall(b"Send hex ciphertext:\n")
        data = conn.recv(8192).strip()

        try:
            raw = bytes.fromhex(data.decode())
        except:
            conn.sendall(b"ERROR\n")
            return

        if srv.decrypt(raw):
            conn.sendall(b"OK\n")
        else:
            conn.sendall(b"ERROR\n")

    else:
        conn.sendall(b"Invalid option\n")


def main():
    srv = PaddingOracleServer()
    print(f"[+] Padding Oracle Server running on port {PORT}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT))
        s.listen()

        while True:
            conn, addr = s.accept()
            with conn:
                handle_client(conn, srv)


if __name__ == "__main__":
    main()

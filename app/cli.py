import asyncio
import time
from rich.prompt import Prompt

from app import crypto_classical, crypto_kyber, networking, metrics


async def chat(writer, classical_key, pq_key):
    loop = asyncio.get_event_loop()

    while True:
        msg = await loop.run_in_executor(None, lambda: input("> ").encode())

        # Classical encryption (REAL messaging channel)
        t0 = time.perf_counter()
        c_cipher = crypto_classical.encrypt(classical_key, msg)
        metrics.encryption_time.labels("classical").observe(time.perf_counter() - t0)

        # PQ encryption (BENCHMARK ONLY)
        t1 = time.perf_counter()
        p_cipher = crypto_kyber.encrypt_msg(pq_key, msg)
        metrics.encryption_time.labels("pq").observe(time.perf_counter() - t1)

        payload = len(c_cipher).to_bytes(4, "big") + c_cipher + p_cipher
        await networking.send(writer, payload)

        metrics.messages_sent.labels("both").inc()


async def receive(reader, classical_key):
    while True:
        data = await networking.recv(reader)

        c_len = int.from_bytes(data[:4], "big")
        c_cipher = data[4 : 4 + c_len]

        plaintext = crypto_classical.decrypt(classical_key, c_cipher)
        print(f"\n[Peer] {plaintext.decode()}")


async def main():
    name = Prompt.ask("Your name")
    listen_port = int(Prompt.ask("Listen port"))
    peer_ip = Prompt.ask("Peer IP")
    peer_port = int(Prompt.ask("Peer port"))

    metrics_port = 8000 + (listen_port % 1000)
    metrics.start_metrics(metrics_port)
    print(f"[+] Metrics at http://localhost:{metrics_port}/metrics")

    c_priv, c_pub = crypto_classical.generate_keypair()
    pq_priv, pq_pub = crypto_kyber.generate_keypair()

    reader = writer = None
    is_server = listen_port < peer_port

    if is_server:
        async def handler(r, w):
            nonlocal reader, writer
            reader, writer = r, w

        server = await asyncio.start_server(handler, "0.0.0.0", listen_port)
        print("[+] Acting as server, waiting for peer...")
        async with server:
            while reader is None:
                await asyncio.sleep(0.2)
    else:
        print("[+] Acting as client, connecting...")
        reader, writer = await asyncio.open_connection(peer_ip, peer_port)

    # -------- HANDSHAKE --------

    # Classical
    if is_server:
        peer_c_pub = await networking.recv(reader)
        await networking.send(writer, c_pub.public_bytes_raw())
    else:
        await networking.send(writer, c_pub.public_bytes_raw())
        peer_c_pub = await networking.recv(reader)

    classical_key = crypto_classical.derive_shared_key(c_priv, peer_c_pub)

    # PQ (benchmark handshake only)
    if is_server:
        await networking.recv(reader)
        await networking.send(writer, pq_pub)
    else:
        await networking.send(writer, pq_pub)
        await networking.recv(reader)

    print("[+] Secure channel established")

    await asyncio.gather(
        chat(writer, classical_key, pq_priv),   # pq_priv only used for encryption timing
        receive(reader, classical_key),
    )


if __name__ == "__main__":
    asyncio.run(main())

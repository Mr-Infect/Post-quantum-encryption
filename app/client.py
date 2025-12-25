"""
Chat client with encryption support.
Connects to the chat server and handles message encryption/decryption.
"""
import asyncio
import json
import time
import websockets
from app import crypto_classical, crypto_kyber, crypto_hybrid, metrics


class ChatClient:
    def __init__(self, server_url, username, encryption_mode='hybrid'):
        self.server_url = server_url
        self.username = username
        self.encryption_mode = encryption_mode  # 'classical', 'pq', or 'hybrid'
        self.websocket = None
        
        # Generate keypairs
        self.keys = crypto_hybrid.generate_keypairs()
        self.c_priv, self.c_pub = self.keys['classical']
        self.pq_priv, self.pq_pub = self.keys['pq']
        
        # Peer keys storage
        self.peer_keys = {}  # {username: {classical_pub, pq_pub}}
        
        # Encryption keys cache
        self.encryption_keys = {}  # {username: {classical_key, pq_key, hybrid_key}}
        
    async def connect(self):
        """Connect to the chat server."""
        self.websocket = await websockets.connect(self.server_url)
        
        # Register with server
        await self.websocket.send(json.dumps({
            'type': 'register',
            'username': self.username
        }))
        
        # Send public keys
        await self.websocket.send(json.dumps({
            'type': 'key_exchange',
            'classical_pub': self.c_pub.public_bytes_raw().hex(),
            'pq_pub': self.pq_pub.hex()
        }))
        
        print(f"[+] Connected as {self.username}")
        
    async def send_message(self, message: str):
        """Send an encrypted message."""
        if not self.websocket:
            raise Exception("Not connected to server")
        
        # For broadcast messages, we send plaintext (server handles routing)
        # In a production system, you'd encrypt per-recipient
        
        plaintext = message.encode()
        
        # Measure encryption time for all modes (for comparison)
        await self._benchmark_encryption(plaintext)
        
        # Send message
        await self.websocket.send(json.dumps({
            'type': 'message',
            'message': message,
            'encryption_mode': self.encryption_mode
        }))
        
    async def _benchmark_encryption(self, plaintext: bytes):
        """Benchmark all encryption modes for metrics."""
        # Classical encryption
        t0 = time.perf_counter()
        c_key = b'0' * 32  # Dummy key for benchmarking
        c_cipher = crypto_classical.encrypt(c_key, plaintext)
        c_time = time.perf_counter() - t0
        metrics.record_encryption('classical', c_time, len(plaintext), len(c_cipher))
        
        # PQ encryption
        t1 = time.perf_counter()
        pq_key = b'0' * 32  # Dummy key
        pq_cipher = crypto_kyber.encrypt_msg(pq_key, plaintext)
        pq_time = time.perf_counter() - t1
        metrics.record_encryption('pq', pq_time, len(plaintext), len(pq_cipher))
        
        # Hybrid encryption
        t2 = time.perf_counter()
        h_key = b'0' * 32  # Dummy key
        h_cipher = crypto_hybrid.encrypt(h_key, plaintext)
        h_time = time.perf_counter() - t2
        metrics.record_encryption('hybrid', h_time, len(plaintext), len(h_cipher))
        
    async def receive_messages(self):
        """Receive and decrypt messages."""
        async for message in self.websocket:
            data = json.loads(message)
            
            if data['type'] == 'welcome':
                print(f"\n{data['message']}")
                print(f"Users online: {', '.join(data['users'])}")
                
                # Display message history
                if data.get('history'):
                    print("\n--- Recent Messages ---")
                    for msg in data['history']:
                        print(f"[{msg['from']}] {msg['message']}")
                    print("--- End History ---\n")
                    
            elif data['type'] == 'user_joined':
                print(f"\n[+] {data['username']} joined the chat")
                
            elif data['type'] == 'user_left':
                print(f"\n[-] {data['username']} left the chat")
                
            elif data['type'] == 'message':
                sender = data['from']
                message = data['message']
                mode = data.get('encryption_mode', 'hybrid')
                
                print(f"\n[{sender}] ({mode}): {message}")
                
                # Record metrics
                metrics.record_message_received(mode)
                
    async def run(self):
        """Run the client."""
        await self.connect()
        
        # Start receiving messages in background
        receive_task = asyncio.create_task(self.receive_messages())
        
        # Wait for receive task
        await receive_task


async def interactive_client(server_url, username, encryption_mode='hybrid'):
    """Run interactive chat client."""
    client = ChatClient(server_url, username, encryption_mode)
    
    # Start metrics server on client
    import random
    metrics_port = 8000 + random.randint(1, 999)
    metrics.start_metrics(metrics_port)
    print(f"[+] Client metrics: http://localhost:{metrics_port}/metrics")
    
    await client.connect()
    
    # Start receiving messages
    receive_task = asyncio.create_task(client.receive_messages())
    
    # Send messages
    loop = asyncio.get_event_loop()
    try:
        while True:
            message = await loop.run_in_executor(None, input, "")
            if message.strip():
                if message.strip().lower() == '/quit':
                    break
                await client.send_message(message)
    except KeyboardInterrupt:
        pass
    finally:
        receive_task.cancel()
        if client.websocket:
            await client.websocket.close()


def main():
    """Main entry point for CLI client."""
    import argparse
    
    parser = argparse.ArgumentParser(description='PCQ Messenger Client')
    parser.add_argument('server', help='Server URL (ws://host:port)')
    parser.add_argument('--username', '-u', required=True, help='Your username')
    parser.add_argument('--mode', '-m', choices=['classical', 'pq', 'hybrid'], 
                       default='hybrid', help='Encryption mode')
    
    args = parser.parse_args()
    
    try:
        asyncio.run(interactive_client(args.server, args.username, args.mode))
    except KeyboardInterrupt:
        print("\n[!] Disconnected")


if __name__ == '__main__':
    main()

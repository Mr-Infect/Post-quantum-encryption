"""
Multi-user chat server with WebSocket support.
Handles encryption key exchange and message routing.
"""
import asyncio
import json
import time
import websockets
from collections import defaultdict
from datetime import datetime
from app import crypto_classical, crypto_kyber, crypto_hybrid, metrics


class ChatServer:
    def __init__(self, host="0.0.0.0", port=8080, metrics_port=9090):
        self.host = host
        self.port = port
        self.metrics_port = metrics_port
        
        # Connected clients: {websocket: user_info}
        self.clients = {}
        
        # User keys: {username: {classical_pub, pq_pub, ...}}
        self.user_keys = {}
        
        # Message history (last 100 messages)
        self.message_history = []
        self.max_history = 100
        
    async def register(self, websocket, username):
        """Register a new client."""
        self.clients[websocket] = {
            'username': username,
            'connected_at': datetime.now().isoformat(),
        }
        metrics.active_connections.set(len(self.clients))
        metrics.total_users.set(len(self.clients))
        
        print(f"[+] {username} connected. Total users: {len(self.clients)}")
        
    async def unregister(self, websocket):
        """Unregister a client."""
        if websocket in self.clients:
            username = self.clients[websocket]['username']
            del self.clients[websocket]
            if username in self.user_keys:
                del self.user_keys[username]
            
            metrics.active_connections.set(len(self.clients))
            metrics.total_users.set(len(self.clients))
            
            print(f"[-] {username} disconnected. Total users: {len(self.clients)}")
            
            # Notify others
            await self.broadcast({
                'type': 'user_left',
                'username': username,
                'timestamp': datetime.now().isoformat()
            })
    
    async def broadcast(self, message, exclude=None):
        """Broadcast message to all connected clients."""
        if self.clients:
            message_json = json.dumps(message)
            tasks = []
            for client in self.clients:
                if client != exclude:
                    tasks.append(client.send(message_json))
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
    
    async def handle_client(self, websocket):
        """Handle individual client connection."""
        username = None
        try:
            # Wait for registration
            async for message in websocket:
                data = json.loads(message)
                
                if data['type'] == 'register':
                    username = data['username']
                    await self.register(websocket, username)
                    
                    # Send welcome message
                    await websocket.send(json.dumps({
                        'type': 'welcome',
                        'message': f'Welcome to PCQ Messenger, {username}!',
                        'users': [info['username'] for info in self.clients.values()],
                        'history': self.message_history[-50:]  # Last 50 messages
                    }))
                    
                    # Notify others
                    await self.broadcast({
                        'type': 'user_joined',
                        'username': username,
                        'timestamp': datetime.now().isoformat()
                    }, exclude=websocket)
                    
                elif data['type'] == 'key_exchange':
                    # Store user's public keys
                    self.user_keys[username] = {
                        'classical_pub': data['classical_pub'],
                        'pq_pub': data['pq_pub']
                    }
                    
                    # Send acknowledgment
                    await websocket.send(json.dumps({
                        'type': 'key_exchange_ack',
                        'status': 'success'
                    }))
                    
                elif data['type'] == 'message':
                    # Broadcast encrypted message
                    msg_data = {
                        'type': 'message',
                        'from': username,
                        'message': data['message'],
                        'encryption_mode': data.get('encryption_mode', 'hybrid'),
                        'timestamp': datetime.now().isoformat()
                    }
                    
                    # Add to history
                    self.message_history.append(msg_data)
                    if len(self.message_history) > self.max_history:
                        self.message_history.pop(0)
                    
                    # Broadcast to all clients
                    await self.broadcast(msg_data, exclude=websocket)
                    
                    # Record metrics
                    mode = data.get('encryption_mode', 'hybrid')
                    metrics.record_message_sent(mode)
                    
                elif data['type'] == 'get_user_keys':
                    # Send requested user's public keys
                    target_user = data['username']
                    if target_user in self.user_keys:
                        await websocket.send(json.dumps({
                            'type': 'user_keys',
                            'username': target_user,
                            'keys': self.user_keys[target_user]
                        }))
                    
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            print(f"[!] Error handling client {username}: {e}")
            import traceback
            traceback.print_exc()
        finally:
            if websocket in self.clients:
                await self.unregister(websocket)
    
    async def start(self):
        """Start the chat server."""
        # Start metrics server
        metrics.start_metrics(self.metrics_port)
        print(f"[+] Metrics server started on port {self.metrics_port}")
        
        # Initialize security levels
        metrics.set_security_level("classical", crypto_classical.get_security_level())
        metrics.set_security_level("pq", crypto_kyber.get_security_level())
        metrics.set_security_level("hybrid", crypto_hybrid.get_security_level())
        
        # Set key sizes
        kyber_sizes = crypto_kyber.get_key_sizes()
        metrics.set_key_sizes("pq", 
                            public=kyber_sizes['public_key'],
                            private=kyber_sizes['private_key'],
                            ciphertext=kyber_sizes['ciphertext'])
        metrics.set_key_sizes("classical", public=32, private=32, ciphertext=0)
        
        print(f"[+] Starting chat server on {self.host}:{self.port}")
        async with websockets.serve(self.handle_client, self.host, self.port):
            await asyncio.Future()  # Run forever


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='PCQ Messenger Server')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8080, help='WebSocket port')
    parser.add_argument('--metrics-port', type=int, default=9090, help='Metrics port')
    
    args = parser.parse_args()
    
    server = ChatServer(args.host, args.port, args.metrics_port)
    
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        print("\n[!] Server stopped by user")


if __name__ == '__main__':
    main()

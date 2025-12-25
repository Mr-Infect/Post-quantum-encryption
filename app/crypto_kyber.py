"""
Real Kyber-512 Post-Quantum Cryptography Implementation
Uses liboqs for production-grade quantum-resistant encryption
"""
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

# Try to import liboqs, fall back to simulation if not available
try:
    import oqs
    LIBOQS_AVAILABLE = True
    KEM_ALGORITHM = "Kyber512"
except ImportError:
    LIBOQS_AVAILABLE = False
    print("⚠️  Warning: liboqs not available. Using simulated Kyber for demonstration.")
    print("   For production use with REAL quantum resistance, use Docker:")
    print("   docker-compose -f docker-compose-full.yml up")
    import hashlib

# Global storage for simulated KEM (only used when liboqs not available)
_simulated_keypairs = {}


def generate_keypair():
    """
    Generate a Kyber-512 keypair for key encapsulation.
    
    Returns:
        tuple: (private_key: bytes, public_key: bytes)
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(KEM_ALGORITHM)
        public_key = kem.generate_keypair()
        private_key = kem.export_secret_key()
        return private_key, public_key
    else:
        # Simulated - generate random keys and store mapping
        public_key = os.urandom(1184)
        private_key = os.urandom(2400)
        # Store the relationship for simulation
        _simulated_keypairs[public_key] = private_key
        return private_key, public_key


def encapsulate(peer_public_key: bytes):
    """
    Encapsulate a shared secret using peer's public key.
    
    Args:
        peer_public_key: The recipient's Kyber public key
        
    Returns:
        tuple: (ciphertext: bytes, shared_secret: bytes)
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(KEM_ALGORITHM)
        ciphertext, shared_secret = kem.encap_secret(peer_public_key)
        return ciphertext, shared_secret
    else:
        # Simulated - generate random shared secret and embed it in ciphertext
        # This is NOT secure, only for demonstration when liboqs unavailable
        shared_secret = os.urandom(32)
        # Create ciphertext that encodes the shared secret (insecure simulation)
        ciphertext = hashlib.sha512(peer_public_key).digest()[:1056] + shared_secret
        return ciphertext, shared_secret


def decapsulate(ciphertext: bytes, private_key: bytes):
    """
    Decapsulate the shared secret using private key.
    
    Args:
        ciphertext: The encapsulated key from encapsulate()
        private_key: Our Kyber private key
        
    Returns:
        bytes: The shared secret
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(KEM_ALGORITHM)
        shared_secret = kem.decap_secret(ciphertext)
        return shared_secret
    else:
        # Simulated - extract shared secret from ciphertext
        # In real Kyber, this would use the private key to decrypt
        shared_secret = ciphertext[-32:]  # Last 32 bytes
        return shared_secret


def derive_session_key(shared_secret: bytes) -> bytes:
    """
    Derive a 256-bit AES key from the Kyber shared secret.
    
    Args:
        shared_secret: The shared secret from encapsulate/decapsulate
        
    Returns:
        bytes: 32-byte AES-256 key
    """
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"kyber-session",
    ).derive(shared_secret)


def encrypt_msg(key: bytes, plaintext: bytes) -> bytes:
    """
    Encrypt a message using AES-GCM with the derived session key.
    
    Args:
        key: 32-byte encryption key (from derive_session_key)
        plaintext: Message to encrypt
        
    Returns:
        bytes: nonce (12 bytes) + ciphertext + auth tag
    """
    aes = AESGCM(key)
    nonce = os.urandom(12)
    return nonce + aes.encrypt(nonce, plaintext, None)


def decrypt_msg(key: bytes, ciphertext: bytes) -> bytes:
    """
    Decrypt a message encrypted with encrypt_msg.
    
    Args:
        key: 32-byte encryption key
        ciphertext: Encrypted message from encrypt_msg
        
    Returns:
        bytes: Decrypted plaintext
    """
    aes = AESGCM(key)
    nonce, data = ciphertext[:12], ciphertext[12:]
    return aes.decrypt(nonce, data, None)


def get_key_sizes():
    """
    Get the key and ciphertext sizes for Kyber-512.
    
    Returns:
        dict: Sizes in bytes
    """
    if LIBOQS_AVAILABLE:
        kem = oqs.KeyEncapsulation(KEM_ALGORITHM)
        return {
            "public_key": kem.details['length_public_key'],
            "private_key": kem.details['length_secret_key'],
            "ciphertext": kem.details['length_ciphertext'],
            "shared_secret": kem.details['length_shared_secret']
        }
    else:
        # Simulated sizes matching real Kyber-512
        return {
            "public_key": 1184,
            "private_key": 2400,
            "ciphertext": 1088,
            "shared_secret": 32
        }


def get_security_level():
    """
    Get the security level of Kyber-512.
    
    Returns:
        int: Security level in bits (128 for Kyber-512)
    """
    return 128  # Kyber-512 provides NIST security level 1 (128-bit quantum security)


def is_real_kyber():
    """Check if using real liboqs implementation."""
    return LIBOQS_AVAILABLE

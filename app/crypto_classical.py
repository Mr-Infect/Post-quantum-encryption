"""
Classical (X25519 + AES-GCM) Cryptography
Provides forward secrecy and authenticated encryption
"""
import time
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from os import urandom


def generate_keypair():
    """Generate X25519 keypair for ECDH."""
    priv = x25519.X25519PrivateKey.generate()
    return priv, priv.public_key()


def derive_shared_key(private, peer_public_bytes):
    """Derive shared secret using ECDH."""
    peer_pub = x25519.X25519PublicKey.from_public_bytes(peer_public_bytes)
    shared = private.exchange(peer_pub)
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"classical-session",
    ).derive(shared)


def encrypt(key, plaintext: bytes):
    """Encrypt using AES-256-GCM."""
    aes = AESGCM(key)
    nonce = urandom(12)
    return nonce + aes.encrypt(nonce, plaintext, None)


def decrypt(key, ciphertext: bytes):
    """Decrypt AES-256-GCM ciphertext."""
    aes = AESGCM(key)
    nonce, data = ciphertext[:12], ciphertext[12:]
    return aes.decrypt(nonce, data, None)


def get_security_level():
    """
    Get the security level of X25519.
    
    Returns:
        int: Security level in bits (128 for X25519)
    """
    return 128  # X25519 provides ~128-bit classical security

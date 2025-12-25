"""
Hybrid Encryption combining Classical and Post-Quantum cryptography.
Provides defense-in-depth: secure if EITHER algorithm remains unbroken.
"""
import time
from app import crypto_classical, crypto_kyber
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


def generate_keypairs():
    """
    Generate both classical and PQ keypairs.
    
    Returns:
        dict: {
            'classical': (priv, pub),
            'pq': (priv, pub)
        }
    """
    c_priv, c_pub = crypto_classical.generate_keypair()
    pq_priv, pq_pub = crypto_kyber.generate_keypair()
    
    return {
        'classical': (c_priv, c_pub),
        'pq': (pq_priv, pq_pub)
    }


def derive_hybrid_key(classical_shared: bytes, pq_shared: bytes) -> bytes:
    """
    Combine classical and PQ shared secrets into a single hybrid key.
    Security: Secure if EITHER algorithm is unbroken.
    
    Args:
        classical_shared: Shared secret from X25519 ECDH
        pq_shared: Shared secret from Kyber KEM
        
    Returns:
        bytes: 32-byte hybrid encryption key
    """
    combined = classical_shared + pq_shared
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"hybrid-pq-classical",
    ).derive(combined)


def encrypt(hybrid_key: bytes, plaintext: bytes) -> bytes:
    """
    Encrypt message using hybrid key.
    Uses AES-256-GCM for actual encryption.
    
    Args:
        hybrid_key: Key from derive_hybrid_key()
        plaintext: Message to encrypt
        
    Returns:
        bytes: Encrypted ciphertext
    """
    return crypto_classical.encrypt(hybrid_key, plaintext)


def decrypt(hybrid_key: bytes, ciphertext: bytes) -> bytes:
    """
    Decrypt message using hybrid key.
    
    Args:
        hybrid_key: Key from derive_hybrid_key()
        ciphertext: Encrypted message
        
    Returns:
        bytes: Decrypted plaintext
    """
    return crypto_classical.decrypt(hybrid_key, ciphertext)


def get_security_level():
    """
    Get the effective security level of hybrid encryption.
    
    Returns:
        int: Security level in bits (max of both algorithms)
    """
    # Hybrid security is at least as strong as the stronger algorithm
    return max(crypto_classical.get_security_level(), 
               crypto_kyber.get_security_level())

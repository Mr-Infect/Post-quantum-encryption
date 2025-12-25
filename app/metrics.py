"""
Enhanced Prometheus metrics for encryption comparison.
Tracks Classical vs Post-Quantum vs Hybrid encryption performance.
"""
from prometheus_client import (
    start_http_server,
    Histogram,
    Counter,
    Gauge,
)
import threading


# Timing metrics
handshake_time = Histogram(
    "handshake_time_seconds",
    "Key exchange duration",
    ["mode"],  # classical, pq, hybrid
)

encryption_time = Histogram(
    "encryption_time_seconds",
    "Encryption duration",
    ["mode"],
)

decryption_time = Histogram(
    "decryption_time_seconds",
    "Decryption duration",
    ["mode"],
)

message_latency = Histogram(
    "message_latency_seconds",
    "End-to-end message latency",
    ["mode"],
)

# Size metrics
ciphertext_size = Gauge(
    "ciphertext_size_bytes",
    "Ciphertext size",
    ["mode"],
)

key_size = Gauge(
    "key_size_bytes",
    "Public key size",
    ["mode", "key_type"],  # key_type: public, private, ciphertext
)

# Security metrics
security_level = Gauge(
    "security_level_bits",
    "Estimated security level in bits",
    ["mode"],
)

# Performance metrics
encryption_overhead = Gauge(
    "encryption_overhead_ratio",
    "Ciphertext size / plaintext size ratio",
    ["mode"],
)

throughput = Gauge(
    "throughput_bytes_per_second",
    "Encryption throughput",
    ["mode"],
)

# Counter metrics
messages_sent = Counter(
    "messages_sent_total",
    "Messages sent",
    ["mode"],
)

messages_received = Counter(
    "messages_received_total",
    "Messages received",
    ["mode"],
)

handshake_success = Counter(
    "handshake_success_total",
    "Successful key exchanges",
    ["mode"],
)

handshake_failure = Counter(
    "handshake_failure_total",
    "Failed key exchanges",
    ["mode"],
)

# Connection metrics
active_connections = Gauge(
    "active_connections",
    "Number of active chat connections",
)

total_users = Gauge(
    "total_users",
    "Total number of connected users",
)


def start_metrics(port: int):
    """Start Prometheus metrics HTTP server."""
    thread = threading.Thread(
        target=start_http_server,
        args=(port, "0.0.0.0"),
        daemon=True,
    )
    thread.start()


def record_encryption(mode: str, duration: float, plaintext_size: int, ciphertext_size: int):
    """
    Record encryption metrics.
    
    Args:
        mode: 'classical', 'pq', or 'hybrid'
        duration: Time taken in seconds
        plaintext_size: Original message size
        ciphertext_size: Encrypted message size
    """
    encryption_time.labels(mode=mode).observe(duration)
    ciphertext_size.labels(mode=mode).set(ciphertext_size)
    
    if plaintext_size > 0:
        overhead = ciphertext_size / plaintext_size
        encryption_overhead.labels(mode=mode).set(overhead)
        
        if duration > 0:
            tput = plaintext_size / duration
            throughput.labels(mode=mode).set(tput)


def record_decryption(mode: str, duration: float):
    """Record decryption timing."""
    decryption_time.labels(mode=mode).observe(duration)


def record_handshake(mode: str, duration: float, success: bool = True):
    """Record key exchange metrics."""
    handshake_time.labels(mode=mode).observe(duration)
    if success:
        handshake_success.labels(mode=mode).inc()
    else:
        handshake_failure.labels(mode=mode).inc()


def record_message_sent(mode: str):
    """Record message sent."""
    messages_sent.labels(mode=mode).inc()


def record_message_received(mode: str):
    """Record message received."""
    messages_received.labels(mode=mode).inc()


def set_security_level(mode: str, bits: int):
    """Set security level for a mode."""
    security_level.labels(mode=mode).set(bits)


def set_key_sizes(mode: str, public: int = 0, private: int = 0, ciphertext: int = 0):
    """Set key sizes for a mode."""
    if public > 0:
        key_size.labels(mode=mode, key_type="public").set(public)
    if private > 0:
        key_size.labels(mode=mode, key_type="private").set(private)
    if ciphertext > 0:
        key_size.labels(mode=mode, key_type="ciphertext").set(ciphertext)

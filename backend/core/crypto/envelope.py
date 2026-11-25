"""KMS-style envelope encryption service for tenant secrets and API credentials."""

import base64
import json
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings


def _get_master_key() -> bytes:
    """Retrieves or derives a 256-bit AES master key from Django settings."""
    raw_key = getattr(settings, "ENCRYPTION_MASTER_KEY", "") or getattr(settings, "SECRET_KEY", "")
    key_bytes = raw_key.encode("utf-8")
    if len(key_bytes) == 32:
        return key_bytes
    # Derive exactly 32 bytes using SHA-256
    import hashlib

    return hashlib.sha256(key_bytes).digest()


def encrypt_secret(plaintext: str, associated_data: str | None = None) -> str:
    """
    Encrypts a secret using envelope encryption (AES-256-GCM):
    1. Generates a unique 256-bit Data Encryption Key (DEK).
    2. Encrypts plaintext with DEK and a random 96-bit nonce.
    3. Encrypts DEK with the Master Key and a separate 96-bit nonce.
    4. Packages encrypted DEK, nonces, and ciphertext into a JSON-serialized Base64 envelope.
    """
    if not isinstance(plaintext, str):
        raise TypeError("Plaintext must be a string.")

    master_key = _get_master_key()
    master_aes = AESGCM(master_key)

    # 1. Generate DEK and data nonce
    dek = AESGCM.generate_key(bit_length=256)
    data_aes = AESGCM(dek)
    data_nonce = secrets.token_bytes(12)  # 96-bit standard GCM nonce

    # 2. Encrypt plaintext
    aad_bytes = associated_data.encode("utf-8") if associated_data else None
    ciphertext = data_aes.encrypt(data_nonce, plaintext.encode("utf-8"), aad_bytes)

    # 3. Encrypt DEK with Master Key
    dek_nonce = secrets.token_bytes(12)
    encrypted_dek = master_aes.encrypt(dek_nonce, dek, b"starehe-envelope-dek")

    # 4. Construct envelope
    envelope = {
        "v": 1,
        "edek": base64.b64encode(encrypted_dek).decode("ascii"),
        "dn": base64.b64encode(dek_nonce).decode("ascii"),
        "n": base64.b64encode(data_nonce).decode("ascii"),
        "ct": base64.b64encode(ciphertext).decode("ascii"),
    }
    return base64.urlsafe_b64encode(json.dumps(envelope).encode("utf-8")).decode("ascii")


def decrypt_secret(envelope_str: str, associated_data: str | None = None) -> str:
    """
    Decrypts an envelope-encrypted secret:
    1. Unpacks JSON envelope from Base64.
    2. Decrypts DEK using the Master Key.
    3. Decrypts ciphertext using decrypted DEK and verifies integrity tag and AAD.
    """
    try:
        raw_json = base64.urlsafe_b64decode(envelope_str.encode("ascii")).decode("utf-8")
        envelope = json.loads(raw_json)

        encrypted_dek = base64.b64decode(envelope["edek"].encode("ascii"))
        dek_nonce = base64.b64decode(envelope["dn"].encode("ascii"))
        data_nonce = base64.b64decode(envelope["n"].encode("ascii"))
        ciphertext = base64.b64decode(envelope["ct"].encode("ascii"))
    except Exception as exc:
        raise ValueError(f"Invalid encryption envelope format: {exc}") from exc

    master_key = _get_master_key()
    master_aes = AESGCM(master_key)

    # Decrypt DEK
    try:
        dek = master_aes.decrypt(dek_nonce, encrypted_dek, b"starehe-envelope-dek")
    except Exception as exc:
        raise ValueError("Master key failed to decrypt Data Encryption Key.") from exc

    # Decrypt ciphertext
    data_aes = AESGCM(dek)
    aad_bytes = associated_data.encode("utf-8") if associated_data else None
    try:
        decrypted_bytes = data_aes.decrypt(data_nonce, ciphertext, aad_bytes)
    except Exception as exc:
        raise ValueError(
            "Ciphertext decryption or authentication tag verification failed."
        ) from exc

    return decrypted_bytes.decode("utf-8")

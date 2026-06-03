"""AES-256-GCM corpus decryption for RLM challenges."""
import base64, requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def decrypt_corpus(cid, key_b64):
    """Decrypt IPFS-stored corpus using AES-256-GCM."""
    data = requests.get(f"https://ipfs.io/ipfs/{cid}", timeout=15).json()
    key = base64.b64decode(key_b64)
    nonce = base64.b64decode(data["nonce"])
    tag = base64.b64decode(data["tag"])
    ct = base64.b64decode(data["ct"])
    plaintext = AESGCM(key).decrypt(nonce, ct + tag, None).decode()
    return plaintext

"""Create a key pair for Snowflake login. The private key stays outside the repo."""

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

key_path = Path.home() / ".snowflake" / "olist_key.p8"
key_path.parent.mkdir(exist_ok=True)

if key_path.exists():
    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
else:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )

public = key.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
)
body = "".join(public.decode().splitlines()[1:-1])

print(f"Private key saved at: {key_path} (never share it)\n")
print("Run this in Snowflake, replacing YOUR_USER:\n")
print(f"ALTER USER YOUR_USER SET RSA_PUBLIC_KEY='{body}';")

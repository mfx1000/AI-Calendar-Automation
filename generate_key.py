#!/usr/bin/env python3
from cryptography.fernet import Fernet
import os

# Generate a valid Fernet key
key = Fernet.generate_key()
print("Generated Fernet Key:")
print(key.decode())
print()
print("Use this key as your ENCRYPTION_KEY in production")

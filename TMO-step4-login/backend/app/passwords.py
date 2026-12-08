"""Password hashing with scrypt, which is part of Python's standard library.

Never store a password itself, only a HASH: a one-way scramble. From the hash
you cannot get the password back, but you can check a typed password by
scrambling it the same way and comparing. A random "salt" is mixed in so two
identical passwords give different hashes, and scrypt is deliberately slow
(about 50 ms) so that guessing millions of passwords is expensive.

Stored format (no "$" characters, because "$" has a special meaning inside
.env files and docker-compose files):
    scrypt:N:r:p:salt_in_hex:hash_in_hex
"""
import hashlib
import hmac
import secrets

_N, _R, _P, _DKLEN = 2**14, 8, 1, 32  # cost settings (about 16 MB of memory)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=_DKLEN
    )
    return f"scrypt:{_N}:{_R}:{_P}:{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """True if `password` matches the stored hash. Never raises."""
    try:
        scheme, n, r, p, salt_hex, hash_hex = stored.split(":")
        if scheme != "scrypt":
            return False
        expected = bytes.fromhex(hash_hex)
        digest = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
    except (ValueError, TypeError):
        return False  # empty, damaged or unknown hash format
    # compare_digest takes the same time wherever the first difference is,
    # so an attacker cannot learn anything from response times.
    return hmac.compare_digest(digest, expected)

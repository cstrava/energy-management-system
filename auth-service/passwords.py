from hashlib import sha256

import bcrypt


LONG_PASSWORD_PREFIX = "bcrypt-sha256:"


def hash_password(password):
    encoded = password.encode("utf-8")
    if len(encoded) <= 72:
        return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=10)).decode("ascii")
    hashed = bcrypt.hashpw(sha256(encoded).hexdigest().encode("ascii"), bcrypt.gensalt(rounds=10))
    return LONG_PASSWORD_PREFIX + hashed.decode("ascii")


def matches_password(password, password_hash):
    encoded = password.encode("utf-8")
    if password_hash.startswith(LONG_PASSWORD_PREFIX):
        encoded = sha256(encoded).hexdigest().encode("ascii")
        password_hash = password_hash[len(LONG_PASSWORD_PREFIX):]
    try:
        return bcrypt.checkpw(encoded[:72], password_hash.encode("ascii"))
    except ValueError:
        return False

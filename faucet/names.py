"""Free names: 24-character random strings with at least one digit (basic-fee)."""

import base64
import hashlib
import hmac
import json
import re
import secrets
import string

# BitShares account name rules: start with letter, then lowercase alnum/dash/dot, 3-63 chars
# No consecutive dashes, no leading/trailing dashes
NAME_RE = re.compile(r"^[a-z][a-z0-9.-]{2,62}$")
# Additional validation: no leading/trailing dash, no consecutive dashes
NAME_VALID_RE = re.compile(r"^[a-z][a-z0-9.]*[a-z0-9]$")
# Basic fee: contains digit or dash, or has no vowels
BASIC_FEE_RE = re.compile(r"[0-9-]|^[^aeiouy]+$")

LETTERS = string.ascii_lowercase
DIGITS = string.digits
ALPHABET = LETTERS + DIGITS  # a-z, 0-9
NAME_LENGTH = 24


def random_name():
    """Generate a 24-char random name with a leading letter and at least one digit."""
    rest = [secrets.choice(ALPHABET) for _ in range(NAME_LENGTH - 2)]
    rest.append(secrets.choice(DIGITS))
    secrets.SystemRandom().shuffle(rest)
    return secrets.choice(LETTERS) + "".join(rest)


def word_pair(name):
    """For the new scheme, the 'pair' is the name itself (each name is unique)."""
    if (
        len(name) == NAME_LENGTH
        and NAME_RE.fullmatch(name)
        and NAME_VALID_RE.fullmatch(name)
        and BASIC_FEE_RE.search(name)
    ):
        return name
    return None


def is_basic_fee(name):
    """The chain's own rule: a digit, a dash or no vowels makes a name cheap."""
    return bool(BASIC_FEE_RE.search(name))


# ---- offers: a note signed by the faucet saying which names it gave out, and until when ----


def _seal(secret, body):
    return hmac.new(secret, b"offer:" + body, hashlib.sha256).digest()


def _b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_offer(secret, names, expires):
    body = json.dumps(
        {"id": secrets.token_hex(8), "names": names, "expires": int(expires)}
    ).encode()
    return _b64(body) + "." + _b64(_seal(secret, body))


def read_offer(secret, text, now):
    """What the offer says, or None if the faucet did not write it or it has run out."""
    try:
        body, seal = (_unb64(part) for part in text.split("."))
    except (AttributeError, ValueError):
        return None
    if not hmac.compare_digest(seal, _seal(secret, body)):
        return None
    offer = json.loads(body)
    return offer if offer["expires"] > now else None

"""Free names: two everyday words and a number, such as maple-river-42."""
import base64
import hashlib
import hmac
import json
import re
import secrets
from pathlib import Path

DIGITS = "23456789"  # no 0 or 1, which are easily read as o and l
HERE = Path(__file__).parent


def _words(filename):
    lines = (HERE / filename).read_text("ascii").split("\n")
    return [line for line in lines if line and not line.startswith("#")]


FIRST, SECOND = _words("words_first.txt"), _words("words_second.txt")
SHAPE = re.compile(r"([a-z]+-[a-z]+)-[2-9]{2}")


def random_name():
    return "-".join([secrets.choice(FIRST), secrets.choice(SECOND),
                     secrets.choice(DIGITS) + secrets.choice(DIGITS)])


def word_pair(name):
    """maple-river-42 -> maple-river. None if this faucet could not have made the name."""
    match = SHAPE.fullmatch(name)
    if not match:
        return None
    first, second = match[1].split("-")
    return match[1] if first in FIRST and second in SECOND else None


def is_basic_fee(name):
    """The chain's own rule: a digit, a dash or no vowels makes a name cheap."""
    return bool(re.search(r"[0-9-]", name)) or not re.search(r"[aeiouy]", name)


# ---- offers: a note signed by the faucet saying which names it gave out, and until when ----

def _seal(secret, body):
    return hmac.new(secret, b"offer:" + body, hashlib.sha256).digest()


def _b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_offer(secret, names, expires):
    body = json.dumps({"id": secrets.token_hex(8), "names": names, "expires": int(expires)}).encode()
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

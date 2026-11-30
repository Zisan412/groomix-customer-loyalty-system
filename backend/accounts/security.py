import hashlib
import unicodedata


def normalize_security_answer(answer):
    return unicodedata.normalize("NFKC", answer).strip().casefold()


def hash_reset_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

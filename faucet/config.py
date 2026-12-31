"""Reads config.toml. A misspelt or missing setting stops the faucet instead of being guessed."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from .chain import MAINNET


@dataclass(frozen=True)
class Config:
    registrar: str
    nodes: list
    mode: str = "preview"
    chain_id: str = MAINNET
    referrer: str = ""
    referrer_percent: float = 0
    key_file: str = ""
    database: str = "faucet.db"
    max_fee: float = 10
    accounts_in_total: int = 1
    accounts_per_day: int = 25
    accounts_per_network_per_day: int = 2
    accounts_per_network_per_hour: int = 5
    offers_per_network_per_hour: int = 10
    offer_minutes: int = 30
    wallet_origins: tuple = ()
    trusted_proxies: tuple = ()
    naming_scheme: str = "random"

    def __post_init__(self):
        for field in fields(self):
            value, kind = getattr(self, field.name), field.type
            wanted = (
                (int, float)
                if kind is float
                else (list, tuple) if kind in (list, tuple) else kind
            )
            if not isinstance(value, wanted) or isinstance(value, bool):
                raise TypeError(f"{field.name} has the wrong kind of value")
            if kind in (int, float) and value < 0:
                raise ValueError(f"{field.name} cannot be negative")
        if self.mode not in ("preview", "live"):
            raise ValueError('mode must be "preview" or "live"')
        if self.mode == "live" and not self.key_file:
            raise ValueError("live mode needs key_file")
        if self.referrer_percent > 100:
            raise ValueError("referrer_percent cannot be over 100")
        if not self.nodes:
            raise ValueError("set at least one node")
        if self.naming_scheme not in ("random", "wordlist"):
            raise ValueError('naming_scheme must be "random" or "wordlist"')


def load(path):
    path = Path(path)
    settings = tomllib.loads(path.read_text("utf8"))
    unknown = set(settings) - {field.name for field in fields(Config)}
    if unknown:
        raise ValueError("unknown settings: " + ", ".join(sorted(unknown)))
    for name in (
        "database",
        "key_file",
    ):  # relative to the settings file, wherever we are started from
        if settings.get(name):
            settings[name] = str(path.parent / Path(settings[name]).expanduser())
    settings.setdefault("database", str(path.parent / "faucet.db"))
    return Config(**settings)

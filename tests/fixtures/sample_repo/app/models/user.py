"""Domain models."""

from dataclasses import dataclass


@dataclass
class User:
    """A simple user record."""

    name: str
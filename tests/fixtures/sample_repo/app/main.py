"""Application entrypoint."""

from app.services.greeter import Greeter
from app.models.user import User


def run() -> str:
    """Run the demo app."""
    user = User(name="Ada")
    return Greeter().greet(user)
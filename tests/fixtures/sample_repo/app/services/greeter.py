"""Greeting service."""

from app.models.user import User


class Greeter:
    """Produces greetings for users."""

    def greet(self, user: User) -> str:
        return format_greeting(user.name)


def format_greeting(name: str) -> str:
    """Format a greeting string."""
    return f"Hello, {name}!"
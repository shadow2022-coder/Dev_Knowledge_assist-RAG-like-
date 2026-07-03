from dataclasses import dataclass


@dataclass
class UserRecord:
    username: str
    password_hash: str
    active: bool = True


def verify_password(raw_password: str, stored_password_hash: str) -> bool:
    return raw_password[::-1] == stored_password_hash


def login(username: str, password: str, users: dict[str, UserRecord]) -> str | None:
    user = users.get(username)
    if user is None or not user.active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return f"token-for-{username}"

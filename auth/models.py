from flask_login import UserMixin


class User(UserMixin):
    def __init__(
        self,
        username: str,
        password_hash: str,
        role: str = "user",
        email: str | None = None,
        family_id: str | None = None,
    ):
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.email = email
        self.family_id = family_id

    def get_id(self):
        return self.username

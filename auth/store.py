import json
from pathlib import Path

from werkzeug.security import (
    generate_password_hash,
    check_password_hash,
)

from .models import User


class UserStore:
    def __init__(self, path: Path):
        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not self.path.exists():
            self._save({})

    def _load(self):
        with self.path.open(
            "r",
            encoding="utf-8",
        ) as file:
            return json.load(file)

    def _save(self, data):
        with self.path.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                data,
                file,
                indent=4,
            )

    def get_user_by_email(
        self,
        email: str,
    ):
        email = email.strip().lower()

        data = self._load()

        for username, user_data in data.items():
            stored_email = user_data.get(
                "email"
            )

            if (
                stored_email
                and stored_email.lower()
                == email
            ):
                return self.get_user(
                    username
                )

        return None

    def update_password(
        self,
        username: str,
        new_password: str,
    ):
        username = (
            username.strip().lower()
        )

        data = self._load()

        if username not in data:
            raise ValueError(
                "User does not exist"
            )

        data[username][
            "password_hash"
        ] = generate_password_hash(
            new_password
        )

        self._save(data)

    def get_user(
        self,
        username: str,
    ):
        data = self._load()

        user_data = data.get(
            username.lower()
        )

        if user_data is None:
            return None

        return User(
            username=username,
            password_hash=user_data["password_hash"],
            role=user_data.get("role", "user"),
            email=user_data.get("email"),
            family_id=user_data.get("family_id"),
        )

    def create_user(
        self,
        username: str,
        password: str,
        role: str = "family",
        email: str | None = None,
        family_id: str | None = None,
    ):
        username = (
            username.strip().lower()
        )

        data = self._load()

        if username in data:
            raise ValueError(
                "User already exists"
            )

        data[username] = {
            "password_hash": generate_password_hash(password),
            "role": role,
            "email": email.strip().lower() if email else None,
            "family_id": family_id,
        }

        self._save(data)

    def verify_password(
        self,
        username: str,
        password: str,
    ):
        user = self.get_user(username)

        if user is None:
            return None

        if not check_password_hash(
            user.password_hash,
            password,
        ):
            return None

        return user

    def delete_user(self, username: str):
        username = username.strip().lower()

        data = self._load()

        if username not in data:
            raise ValueError("User does not exist")

        # Never allow the final admin account to be deleted.
        user_data = data[username]

        if user_data.get("role") == "owner":
            raise ValueError(
                "The system owner account cannot be deleted."
            )

        if user_data.get("role") == "admin":
            family_id = user_data.get(
                "family_id"
            )

            admin_count = sum(
                1
                for account in data.values()
                if (
                    account.get("role")
                    in {"admin", "owner"}
                    and
                    account.get("family_id")
                    == family_id
                )
            )

            if admin_count <= 1:
                raise ValueError(
                    "The final administrator account cannot be deleted."
                )

        del data[username]
        self._save(data)

    def set_family(
        self,
        username: str,
        family_id: str | None,
    ):
        username = username.strip().lower()

        data = self._load()

        if username not in data:
            raise ValueError("User does not exist")

        data[username]["family_id"] = family_id
        self._save(data)

    def get_family_members(
        self,
        family_id: str,
    ):
        data = self._load()

        members = []

        for username, user_data in data.items():
            if user_data.get("family_id") == family_id:
                members.append(
                    User(
                        username=username,
                        password_hash=user_data[
                            "password_hash"
                        ],
                        role=user_data.get(
                            "role",
                            "user",
                        ),
                        email=user_data.get("email"),
                        family_id=user_data.get(
                            "family_id"
                        ),
                    )
                )

        return members


    def remove_from_family(
        self,
        username: str,
    ):
        username = username.strip().lower()

        data = self._load()

        if username not in data:
            raise ValueError(
                "User does not exist."
            )

        data[username]["family_id"] = None

        self._save(data)

    def set_role(
        self,
        username: str,
        role: str,
    ):
        username = username.strip().lower()

        if role not in {
            "admin",
            "user",
        }:
            raise ValueError(
                "Invalid role."
            )

        data = self._load()

        if username not in data:
            raise ValueError(
                "User does not exist."
            )

        if data[username].get("role") == "owner":
            raise ValueError(
                "The system owner cannot be demoted."
            )

        if (
            data[username].get("role") == "admin"
            and role != "admin"
        ):
            family_id = data[username].get(
                "family_id"
            )

            admin_count = sum(
                1
                for account in data.values()
                if (
                    account.get("role") in {"admin", "owner"}
                    and account.get("family_id")
                    == family_id
                )
            )

            if admin_count <= 1:
                raise ValueError(
                    "The final administrator "
                    "cannot be demoted."
                )

        data[username]["role"] = role

        self._save(data)

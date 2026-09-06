import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path


class PasswordResetStore:
    def __init__(
        self,
        path: Path,
        secret_key: str,
    ):
        self.path = Path(path)
        self.secret_key = secret_key.encode(
            "utf-8"
        )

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

    def _hash_code(
        self,
        code: str,
    ) -> str:
        return hmac.new(
            self.secret_key,
            code.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def create_code(
        self,
        username: str,
        email: str,
        expires_minutes: int = 10,
    ) -> str:
        code = (
            f"{secrets.randbelow(1000000):06d}"
        )

        data = self._load()

        data[email.lower()] = {
            "username": (
                username.lower()
            ),
            "code_hash": self._hash_code(
                code
            ),
            "expires_at": (
                time.time()
                + expires_minutes * 60
            ),
            "attempts": 0,
        }

        self._save(data)

        return code

    def verify_code(
        self,
        email: str,
        code: str,
        max_attempts: int = 5,
    ):
        email = email.strip().lower()

        data = self._load()

        reset = data.get(email)

        if reset is None:
            return None

        if time.time() > reset[
            "expires_at"
        ]:
            data.pop(email, None)
            self._save(data)
            return None

        if reset.get(
            "attempts",
            0,
        ) >= max_attempts:
            data.pop(email, None)
            self._save(data)
            return None

        expected_hash = reset[
            "code_hash"
        ]

        actual_hash = self._hash_code(
            code.strip()
        )

        if not hmac.compare_digest(
            expected_hash,
            actual_hash,
        ):
            reset["attempts"] = (
                reset.get(
                    "attempts",
                    0,
                )
                + 1
            )

            data[email] = reset
            self._save(data)

            return None

        return reset["username"]

    def invalidate(
        self,
        email: str,
    ):
        email = email.strip().lower()

        data = self._load()

        data.pop(
            email,
            None,
        )

        self._save(data)

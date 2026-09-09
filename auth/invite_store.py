import hashlib
import json
import secrets
import time
from pathlib import Path


class InviteStore:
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

    def _hash_token(self, token: str):
        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

    def create_invite(
        self,
        family_id: str,
        created_by: str,
        email: str,
        expires_hours: int = 24,
    ):
        token = secrets.token_urlsafe(32)
        token_hash = self._hash_token(token)

        data = self._load()

        data[token_hash] = {
            "family_id": family_id,
            "created_by": created_by,
            "email": email.strip().lower(),
            "created_at": time.time(),
            "expires_at": time.time() + expires_hours * 3600,
            "used": False,
            "used_by": None,
        }

        self._save(data)

        return token

    def get_invite(self, token: str):
        token_hash = self._hash_token(token)

        data = self._load()
        invite = data.get(token_hash)

        if invite is None:
            return None

        if invite.get("used"):
            return None

        if time.time() > invite["expires_at"]:
            data.pop(token_hash, None)
            self._save(data)
            return None

        return invite

    def consume_invite(
        self,
        token: str,
        username: str,
    ):
        token_hash = self._hash_token(token)

        data = self._load()
        invite = data.get(token_hash)

        if invite is None:
            return None

        if invite.get("used"):
            return None

        if time.time() > invite["expires_at"]:
            data.pop(token_hash, None)
            self._save(data)
            return None

        invite["used"] = True
        invite["used_by"] = username
        invite["used_at"] = time.time()

        data[token_hash] = invite
        self._save(data)

        return invite
    def get_pending_invites(
        self,
        family_id: str,
    ):
        data = self._load()
        pending = []

        for token_hash, invite in data.items():
            if (
                invite.get("family_id") == family_id
                and not invite.get("used", False)
                and time.time() <= invite.get(
                    "expires_at",
                    0,
                )
            ):
                pending.append(
                    {
                        "token_hash": token_hash,
                        **invite,
                    }
                )

        return pending


    def revoke_invite(
        self,
        token_hash: str,
    ):
        data = self._load()

        if token_hash not in data:
            raise ValueError(
                "Invite does not exist."
            )

        data.pop(token_hash)

        self._save(data)

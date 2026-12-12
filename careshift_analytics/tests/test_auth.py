import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from jose import jwt

from api import utils

SECRET = utils.cng.SECRET_KEY


class FakeRepo:
    def __init__(self, user):
        self.user = user

    async def get_by_id(self, pk, conn):
        return self.user


def run(token, repo):
    credentials = SimpleNamespace(credentials=token)
    return asyncio.run(utils.get_current_user(token=credentials, conn=None, user_repo=repo))


def test_valid_token_returns_user():
    user = SimpleNamespace(id=1, role="caregiver")
    token = jwt.encode({"user_id": 1}, SECRET, algorithm="HS256")
    assert run(token, FakeRepo(user)) is user


def test_token_signed_with_other_key_is_rejected():
    token = jwt.encode({"user_id": 1}, "another-key", algorithm="HS256")
    with pytest.raises(HTTPException) as exc:
        run(token, FakeRepo(None))
    assert exc.value.status_code == 401


def test_token_without_user_id_is_rejected():
    token = jwt.encode({}, SECRET, algorithm="HS256")
    with pytest.raises(HTTPException) as exc:
        run(token, FakeRepo(None))
    assert exc.value.status_code == 401


def test_unknown_user_gives_404():
    token = jwt.encode({"user_id": 5}, SECRET, algorithm="HS256")
    with pytest.raises(HTTPException) as exc:
        run(token, FakeRepo(None))
    assert exc.value.status_code == 404


def test_require_role():
    check = utils.require_role("admin")
    assert check(current_user=SimpleNamespace(role="admin")).role == "admin"
    with pytest.raises(HTTPException) as exc:
        check(current_user=SimpleNamespace(role="patient"))
    assert exc.value.status_code == 403

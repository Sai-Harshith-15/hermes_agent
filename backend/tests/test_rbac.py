import pytest
from app.core.rbac import RequireRole, ROLE_HIERARCHY
from app.models.users import User


def test_role_hierarchy_levels():
    assert ROLE_HIERARCHY["owner"] > ROLE_HIERARCHY["operator"]
    assert ROLE_HIERARCHY["operator"] > ROLE_HIERARCHY["viewer"]
    assert ROLE_HIERARCHY["admin"] == ROLE_HIERARCHY["owner"]


def test_require_role_owner_can_access_owner():
    checker = RequireRole(["owner"])
    user = User(username="test", hashed_password="x", role="owner")
    result = checker(user)
    assert result.username == "test"


def test_require_role_owner_can_access_operator():
    checker = RequireRole(["operator"])
    user = User(username="test", hashed_password="x", role="owner")
    result = checker(user)
    assert result.username == "test"


def test_require_role_viewer_cannot_access_operator():
    from fastapi import HTTPException
    checker = RequireRole(["operator"])
    user = User(username="test", hashed_password="x", role="viewer")
    with pytest.raises(HTTPException) as exc_info:
        checker(user)
    assert exc_info.value.status_code == 403


def test_require_role_viewer_cannot_access_owner():
    from fastapi import HTTPException
    checker = RequireRole(["owner"])
    user = User(username="test", hashed_password="x", role="viewer")
    with pytest.raises(HTTPException) as exc_info:
        checker(user)
    assert exc_info.value.status_code == 403


def test_require_role_operator_can_access_operator():
    checker = RequireRole(["operator"])
    user = User(username="test", hashed_password="x", role="operator")
    result = checker(user)
    assert result.username == "test"


def test_require_role_operator_cannot_access_owner():
    from fastapi import HTTPException
    checker = RequireRole(["owner"])
    user = User(username="test", hashed_password="x", role="operator")
    with pytest.raises(HTTPException) as exc_info:
        checker(user)
    assert exc_info.value.status_code == 403

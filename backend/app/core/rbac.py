from fastapi import Depends, HTTPException, status
from app.api.deps import get_current_user
from app.models.users import User

ROLE_HIERARCHY = {
    "owner": 3,
    "admin": 3,
    "operator": 2,
    "viewer": 1,
}


class RequireRole:
    def __init__(self, allowed_roles: list[str]):
        self.allowed_roles = allowed_roles
        self._min_level = min(ROLE_HIERARCHY.get(r, 0) for r in allowed_roles)

    def __call__(self, user: User = Depends(get_current_user)) -> User:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        if user_level < self._min_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted",
            )
        return user

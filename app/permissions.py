from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.auth import get_current_user
from app.models import User


ROLE_PERMISSIONS = {
    "Admin": {
        "documents:read",
        "documents:upload",
        "documents:edit",
        "documents:delete",
        "roles:manage",
        "users:manage",
        "rag:index",
        "rag:search",
        "rag:delete",
    },
    "Analyst": {"documents:read", "documents:upload", "documents:edit", "rag:index", "rag:search"},
    "Auditor": {"documents:read", "documents:review", "rag:search"},
    "Client": {"documents:read", "rag:search"},
}

DEFAULT_ROLES = ["Admin", "Analyst", "Auditor", "Client"]


def role_names(user: User) -> list[str]:
    return [role.role_name for role in user.roles]


def permissions_for_roles(roles: list[str]) -> set[str]:
    permissions: set[str] = set()
    for role in roles:
        permissions.update(ROLE_PERMISSIONS.get(role, set()))
    return permissions


def require_permission(permission: str) -> Callable:
    def dependency(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        permissions = permissions_for_roles(role_names(current_user))
        if permission not in permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing permission: {permission}",
            )
        return current_user

    return dependency

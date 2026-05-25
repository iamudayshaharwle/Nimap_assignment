from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Role, User
from app.permissions import permissions_for_roles, require_permission, role_names
from app.schemas import AssignRoleRequest, PermissionsOut, RoleCreate, RoleOut


router = APIRouter(tags=["Roles and Users"])


@router.post("/roles/create", response_model=RoleOut, status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreate,
    _: Annotated[User, Depends(require_permission("roles:manage"))],
    db: Annotated[Session, Depends(get_db)],
):
    existing_role = db.query(Role).filter(Role.role_name == payload.role_name).first()
    if existing_role:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role already exists")

    role = Role(role_name=payload.role_name)
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


@router.post("/users/assign-role", response_model=list[RoleOut])
def assign_role(
    payload: AssignRoleRequest,
    _: Annotated[User, Depends(require_permission("users:manage"))],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.get(User, payload.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    role = db.query(Role).filter(Role.role_name == payload.role).first()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")

    if role not in user.roles:
        user.roles.append(role)
        db.commit()
        db.refresh(user)
    return user.roles


@router.get("/users/{user_id}/roles", response_model=list[RoleOut])
def get_user_roles(
    user_id: int,
    _: Annotated[User, Depends(require_permission("users:manage"))],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user.roles


@router.get("/users/{user_id}/permissions", response_model=PermissionsOut)
def get_user_permissions(
    user_id: int,
    _: Annotated[User, Depends(require_permission("users:manage"))],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    roles = role_names(user)
    return PermissionsOut(
        user_id=user.id,
        roles=roles,
        permissions=sorted(permissions_for_roles(roles)),
    )

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, FrozenSet, Iterable, Set


class Permission(str, Enum):
    PROJECT_READ = "project:read"
    PROJECT_WRITE = "project:write"
    RUN_CREATE = "run:create"
    RUN_READ = "run:read"
    SIGNOFF_REVIEW = "signoff:review"
    SIGNOFF_APPROVE = "signoff:approve"
    ADMIN = "admin"


class Role(str, Enum):
    VIEWER = "viewer"
    RTL_ENGINEER = "rtl_engineer"
    VERIFICATION_ENGINEER = "verification_engineer"
    SIGNOFF_ENGINEER = "signoff_engineer"
    ADMIN = "admin"


DEFAULT_POLICY: Dict[Role, FrozenSet[Permission]] = {
    Role.VIEWER: frozenset({Permission.PROJECT_READ, Permission.RUN_READ}),
    Role.RTL_ENGINEER: frozenset(
        {
            Permission.PROJECT_READ,
            Permission.PROJECT_WRITE,
            Permission.RUN_CREATE,
            Permission.RUN_READ,
        }
    ),
    Role.VERIFICATION_ENGINEER: frozenset(
        {
            Permission.PROJECT_READ,
            Permission.PROJECT_WRITE,
            Permission.RUN_CREATE,
            Permission.RUN_READ,
        }
    ),
    Role.SIGNOFF_ENGINEER: frozenset(
        {
            Permission.PROJECT_READ,
            Permission.RUN_READ,
            Permission.SIGNOFF_REVIEW,
            Permission.SIGNOFF_APPROVE,
        }
    ),
    Role.ADMIN: frozenset(set(Permission)),
}


@dataclass(frozen=True)
class Principal:
    subject: str
    roles: FrozenSet[Role]

    @classmethod
    def from_roles(cls, subject: str, roles: Iterable[Role]) -> "Principal":
        return cls(subject=subject, roles=frozenset(roles))


def permissions_for(principal: Principal, policy: Dict[Role, FrozenSet[Permission]] = None) -> Set[Permission]:
    active_policy = policy or DEFAULT_POLICY
    permissions: Set[Permission] = set()
    for role in principal.roles:
        permissions.update(active_policy.get(role, frozenset()))
    return permissions


def authorize(principal: Principal, permission: Permission, policy: Dict[Role, FrozenSet[Permission]] = None) -> None:
    allowed = permissions_for(principal, policy)
    if Permission.ADMIN in allowed:
        return
    if permission not in allowed:
        raise PermissionError("%s is not allowed to perform %s" % (principal.subject, permission.value))


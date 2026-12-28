from __future__ import annotations

import builtins
from typing import Any
from uuid import UUID

from pydantic import TypeAdapter

from teamstorm.api._base import BaseAPI
from teamstorm.models.common import GroupModel, UserModel


class GroupsAPI(BaseAPI):
    """
    Tenant-wide user groups (identity groups, distinct from workspace-scoped
    membership managed by WorkspaceGroupsAPI).

    3 ops (UserGroups tag): list, get, list_users. Global (non-workspace-scoped)
    resource -- no method takes a workspace_key.
    """

    def list(
        self,
        *,
        name: str | None = None,
        provider_id: UUID | None = None,
    ) -> list[GroupModel]:
        """
        List every user group visible on this CWM instance.

        :param name: optional name filter.
        :param provider_id: optional identity provider UUID filter.
        :return: every matching GroupModel.
        HTTP: GET /user-groups
        NOTE: this endpoint does not paginate (no fromToken/maxItemsCount on
        the wire) -- a bare array is returned; get_all() is used only as the
        client's generic list-fetch helper.
        """
        params: dict[str, Any] = {}
        if name is not None:
            params["name"] = name
        if provider_id is not None:
            params["providerId"] = str(provider_id)

        data = self.client.get_all("/user-groups", params=params or None)
        return TypeAdapter(list[GroupModel]).validate_python(data)

    def get(self, group: str, *, provider_id: UUID | None = None) -> GroupModel:
        """
        Fetch a single user group by id or name.

        :param group: group UUID or name (path segment).
        :param provider_id: optional identity provider UUID, used to
            disambiguate a name that exists under more than one provider.
        :return: the matching GroupModel.
        HTTP: GET /user-groups/{group}
        """
        params: dict[str, Any] = {}
        if provider_id is not None:
            params["providerId"] = str(provider_id)

        data = self.client.get(f"/user-groups/{group}", params=params or None)
        return GroupModel.model_validate(data)

    def list_users(
        self, group_id: UUID, *, from_token: str | None = None, max_items_count: int = 50
    ) -> builtins.list[UserModel]:
        """Collect all members from the given cursor. Page size is 1–1000 (TeamStorm 4.37+)."""
        params: dict[str, Any] = {"maxItemsCount": max_items_count}
        if from_token is not None:
            params["fromToken"] = from_token
        data = self.client.get_all(f"/user-groups/{group_id}/users", params=params)
        return TypeAdapter(list[UserModel]).validate_python(data)

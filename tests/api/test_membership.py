from unittest.mock import Mock, patch
from uuid import uuid4

from teamstorm.api import TeamStormAPI
from teamstorm.client import TsClient
from teamstorm.models.common import GroupModel, UserModel


def test_group_users_follow_cursor_and_validate_members():
    client = TsClient("https://example.invalid", "offline")
    group_id = uuid4()
    users = [
        {"id": str(uuid4()), "displayName": name, "username": name, "email": f"{name}@example.org"}
        for name in ("alice", "bob")
    ]
    pages = [{"items": users[:1], "nextToken": "next"}, {"items": users[1:]}]
    requests = []

    def fetch(method, path, *, params):
        requests.append((method, path, params.copy()))
        return pages.pop(0)

    with patch.object(client, "_request", side_effect=fetch):
        result = TeamStormAPI(client).groups.list_users(group_id, from_token="start", max_items_count=1)
    assert result == [UserModel.model_validate(user) for user in users]
    assert requests == [
        ("GET", f"/user-groups/{group_id}/users", {"fromToken": token, "maxItemsCount": 1})
        for token in ("start", "next")
    ]


def test_user_groups_read_single_envelope():
    client = Mock(spec=TsClient)
    user_id, group_id = uuid4(), uuid4()
    client.get.return_value = {"items": [{"id": str(group_id), "name": "Support"}]}
    api = TeamStormAPI(client)
    assert api.users.list_groups(user_id) == [GroupModel(id=group_id, name="Support")]
    client.get.assert_called_once_with(f"/users/{user_id}/groups")
    client.get.return_value = {"items": []}
    assert api.users.list_groups(user_id) == []

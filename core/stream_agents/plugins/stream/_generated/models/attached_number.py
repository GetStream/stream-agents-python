from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AttachedNumber")


@_attrs_define
class AttachedNumber:
    """
    Attributes:
        route_id (str):
        sip_uri (str): The SIP URI that the vendor sends the calls to: the Stream trunk with the number as the user
            part, for example sip:+15125551234@sip.stream-io-api.com. For a number on your own SIP trunk, set your carrier
            to send the calls to this URI.
        trunk_id (str):
        agent_config_id (str | Unset): The ID of the agent config that answers the calls to the number. It is absent if
            the router dispatches the calls to a worker.
        sip_password (str | Unset): The password your carrier uses to sign in to the Stream trunk. Set it at your
            carrier together with sip_username. It is set only for a number on your own SIP trunk. An attach of a number
            that is already attached does not return it, so save it and keep it secret.
        sip_username (str | Unset): The username your carrier uses to sign in to the Stream trunk. Set it at your
            carrier together with sip_password. It is set only for a number on your own SIP trunk.
    """

    route_id: str
    sip_uri: str
    trunk_id: str
    agent_config_id: str | Unset = UNSET
    sip_password: str | Unset = UNSET
    sip_username: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        route_id = self.route_id

        sip_uri = self.sip_uri

        trunk_id = self.trunk_id

        agent_config_id = self.agent_config_id

        sip_password = self.sip_password

        sip_username = self.sip_username

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "route_id": route_id,
                "sip_uri": sip_uri,
                "trunk_id": trunk_id,
            }
        )
        if agent_config_id is not UNSET:
            field_dict["agent_config_id"] = agent_config_id
        if sip_password is not UNSET:
            field_dict["sip_password"] = sip_password
        if sip_username is not UNSET:
            field_dict["sip_username"] = sip_username

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        route_id = d.pop("route_id")

        sip_uri = d.pop("sip_uri")

        trunk_id = d.pop("trunk_id")

        agent_config_id = d.pop("agent_config_id", UNSET)

        sip_password = d.pop("sip_password", UNSET)

        sip_username = d.pop("sip_username", UNSET)

        attached_number = cls(
            route_id=route_id,
            sip_uri=sip_uri,
            trunk_id=trunk_id,
            agent_config_id=agent_config_id,
            sip_password=sip_password,
            sip_username=sip_username,
        )

        attached_number.additional_properties = d
        return attached_number

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties

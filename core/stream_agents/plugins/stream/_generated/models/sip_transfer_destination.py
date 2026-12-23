from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SipTransferDestination")


@_attrs_define
class SipTransferDestination:
    """
    Attributes:
        name (str): The name of the destination for the agent, for example Support.
        sip_uri (str): The SIP address of the destination, for example sips:queue@pbx.example.com. Use sips: for TLS.
            The host must be a name, not an IP address. Only a call on a Telnyx or Twilio number can transfer to it.
        warm (bool | Unset): If true, the agent tells the person who answers about the caller before it connects the
            call.
        when (str | Unset): The condition for the agent to transfer the call to this destination, in plain words.
    """

    name: str
    sip_uri: str
    warm: bool | Unset = UNSET
    when: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        sip_uri = self.sip_uri

        warm = self.warm

        when = self.when

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "sip_uri": sip_uri,
            }
        )
        if warm is not UNSET:
            field_dict["warm"] = warm
        if when is not UNSET:
            field_dict["when"] = when

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        name = d.pop("name")

        sip_uri = d.pop("sip_uri")

        warm = d.pop("warm", UNSET)

        when = d.pop("when", UNSET)

        sip_transfer_destination = cls(
            name=name,
            sip_uri=sip_uri,
            warm=warm,
            when=when,
        )

        sip_transfer_destination.additional_properties = d
        return sip_transfer_destination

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

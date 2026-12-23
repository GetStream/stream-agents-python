from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.confirm_consent_command_type import ConfirmConsentCommandType

T = TypeVar("T", bound="ConfirmConsentCommand")


@_attrs_define
class ConfirmConsentCommand:
    """Confirms a consent whose browser went back to the return_url with the status awaiting_confirmation. Only the user of
    the session can confirm it.

        Attributes:
            authorization_id (str): The authorization_id in the query of the return_url.
            confirmation_code (str): The confirmation_code in the query of the return_url.
            type_ (ConfirmConsentCommandType):
    """

    authorization_id: str
    confirmation_code: str
    type_: ConfirmConsentCommandType
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        authorization_id = self.authorization_id

        confirmation_code = self.confirmation_code

        type_ = self.type_.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "authorization_id": authorization_id,
                "confirmation_code": confirmation_code,
                "type": type_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        authorization_id = d.pop("authorization_id")

        confirmation_code = d.pop("confirmation_code")

        type_ = ConfirmConsentCommandType._decode(d.pop("type"))

        confirm_consent_command = cls(
            authorization_id=authorization_id,
            confirmation_code=confirmation_code,
            type_=type_,
        )

        confirm_consent_command.additional_properties = d
        return confirm_consent_command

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

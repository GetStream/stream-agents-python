from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="KeypadSettings")


@_attrs_define
class KeypadSettings:
    """
    Attributes:
        enabled (bool | Unset): If true, the agent hears the keys that a person on the phone presses. Defaults to false.
        end_key (str | Unset): The key that sends the keys pressed before it to the agent. Available values: "#", "*",
            "". The value "" means that only wait_ms sends them. Defaults to "#".
        wait_ms (int | Unset): How long to wait, in milliseconds, after the last key. When the time has passed, the
            agent gets the keys pressed so far. Defaults to 2000.
    """

    enabled: bool | Unset = UNSET
    end_key: str | Unset = UNSET
    wait_ms: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        end_key = self.end_key

        wait_ms = self.wait_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if end_key is not UNSET:
            field_dict["end_key"] = end_key
        if wait_ms is not UNSET:
            field_dict["wait_ms"] = wait_ms

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        end_key = d.pop("end_key", UNSET)

        wait_ms = d.pop("wait_ms", UNSET)

        keypad_settings = cls(
            enabled=enabled,
            end_key=end_key,
            wait_ms=wait_ms,
        )

        keypad_settings.additional_properties = d
        return keypad_settings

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

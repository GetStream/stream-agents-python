from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.credit_day_kind import CreditDayKind

T = TypeVar("T", bound="CreditDay")


@_attrs_define
class CreditDay:
    """
    Attributes:
        amount_micros (int): The sum of the entries, in micros of a US dollar. The sum is below 0 for a refund or a
            dispute, and can be below 0 for an adjustment.
        day (datetime.date): The UTC day, as YYYY-MM-DD.
        entries (int): The number of credit entries.
        kind (CreditDayKind): The kind of the credit entries, such as top_up for credit the organization paid for or
            grant for credit Stream gave.
        organization_id (str): The ID of the organization.
    """

    amount_micros: int
    day: datetime.date
    entries: int
    kind: CreditDayKind
    organization_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_micros = self.amount_micros

        day = self.day.isoformat()

        entries = self.entries

        kind = self.kind.value

        organization_id = self.organization_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_micros": amount_micros,
                "day": day,
                "entries": entries,
                "kind": kind,
                "organization_id": organization_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        amount_micros = d.pop("amount_micros")

        day = datetime.date.fromisoformat(d.pop("day"))

        entries = d.pop("entries")

        kind = CreditDayKind._decode(d.pop("kind"))

        organization_id = d.pop("organization_id")

        credit_day = cls(
            amount_micros=amount_micros,
            day=day,
            entries=entries,
            kind=kind,
            organization_id=organization_id,
        )

        credit_day.additional_properties = d
        return credit_day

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

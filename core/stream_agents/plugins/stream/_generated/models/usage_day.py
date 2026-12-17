from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UsageDay")


@_attrs_define
class UsageDay:
    """
    Attributes:
        app_id (str): The ID of the app.
        audio_ms (int): The audio processed or produced, in milliseconds.
        byok (bool): If true, the work ran on the organization's own provider key.
        cache_write_input_tokens (int): The input tokens written to the provider's cache.
        cached_input_tokens (int): The input tokens read from the provider's cache.
        characters (int): The characters processed, such as text sent to a voice model.
        charged_micros (int): What the organization was charged for the billable work, in micros of a US dollar.
        day (datetime.date): The UTC day, as YYYY-MM-DD.
        input_tokens (int): The input tokens, without cached input tokens and tokens written to the cache.
        meter (str): The kind of work, such as llm, stt, tts, sts or phone.
        model (str): The model that did the work. It is empty for work that has no model.
        organization_id (str): The ID of the organization.
        organization_tier (str): The tier recorded on the events, such as verified or not-verified, or default when none
            was known. A day with events of more than one tier has one item for each tier.
        output_tokens (int): The output tokens.
        provider (str): The provider that did the work. It is empty for work that has no provider.
        requests (int): The number of usage events.
        vendor_cost_micros (int): What the provider charged for all the work, billable or not, in micros of a US dollar.
    """

    app_id: str
    audio_ms: int
    byok: bool
    cache_write_input_tokens: int
    cached_input_tokens: int
    characters: int
    charged_micros: int
    day: datetime.date
    input_tokens: int
    meter: str
    model: str
    organization_id: str
    organization_tier: str
    output_tokens: int
    provider: str
    requests: int
    vendor_cost_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app_id = self.app_id

        audio_ms = self.audio_ms

        byok = self.byok

        cache_write_input_tokens = self.cache_write_input_tokens

        cached_input_tokens = self.cached_input_tokens

        characters = self.characters

        charged_micros = self.charged_micros

        day = self.day.isoformat()

        input_tokens = self.input_tokens

        meter = self.meter

        model = self.model

        organization_id = self.organization_id

        organization_tier = self.organization_tier

        output_tokens = self.output_tokens

        provider = self.provider

        requests = self.requests

        vendor_cost_micros = self.vendor_cost_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app_id": app_id,
                "audio_ms": audio_ms,
                "byok": byok,
                "cache_write_input_tokens": cache_write_input_tokens,
                "cached_input_tokens": cached_input_tokens,
                "characters": characters,
                "charged_micros": charged_micros,
                "day": day,
                "input_tokens": input_tokens,
                "meter": meter,
                "model": model,
                "organization_id": organization_id,
                "organization_tier": organization_tier,
                "output_tokens": output_tokens,
                "provider": provider,
                "requests": requests,
                "vendor_cost_micros": vendor_cost_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        app_id = d.pop("app_id")

        audio_ms = d.pop("audio_ms")

        byok = d.pop("byok")

        cache_write_input_tokens = d.pop("cache_write_input_tokens")

        cached_input_tokens = d.pop("cached_input_tokens")

        characters = d.pop("characters")

        charged_micros = d.pop("charged_micros")

        day = datetime.date.fromisoformat(d.pop("day"))

        input_tokens = d.pop("input_tokens")

        meter = d.pop("meter")

        model = d.pop("model")

        organization_id = d.pop("organization_id")

        organization_tier = d.pop("organization_tier")

        output_tokens = d.pop("output_tokens")

        provider = d.pop("provider")

        requests = d.pop("requests")

        vendor_cost_micros = d.pop("vendor_cost_micros")

        usage_day = cls(
            app_id=app_id,
            audio_ms=audio_ms,
            byok=byok,
            cache_write_input_tokens=cache_write_input_tokens,
            cached_input_tokens=cached_input_tokens,
            characters=characters,
            charged_micros=charged_micros,
            day=day,
            input_tokens=input_tokens,
            meter=meter,
            model=model,
            organization_id=organization_id,
            organization_tier=organization_tier,
            output_tokens=output_tokens,
            provider=provider,
            requests=requests,
            vendor_cost_micros=vendor_cost_micros,
        )

        usage_day.additional_properties = d
        return usage_day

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

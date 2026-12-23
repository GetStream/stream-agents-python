from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.limits_channels import LimitsChannels
    from ..models.sandbox_limits import SandboxLimits
    from ..models.spend_hard_limit import SpendHardLimit


T = TypeVar("T", bound="Limits")


@_attrs_define
class Limits:
    """
    Attributes:
        channels (LimitsChannels | Unset): Limits on each messaging and calling channel, by channel name (sms, whatsapp,
            rcs, imessage, voice, ...).
        low_balance_micros (int | Unset): The balance, in micros, under which the organization is warned.
        sandbox (SandboxLimits | Unset):
        spend_hard_limit (SpendHardLimit | Unset):
        allowed_models (list[str] | None | Unset): Models that organizations on this tier can route to, as
            provider/model. All models are allowed by default.
        max_request_cost_micros (int | Unset): Maximum estimated cost of one request, in millionths of a dollar. The
            value 0 means no limit.
    """

    channels: LimitsChannels | Unset = UNSET
    low_balance_micros: int | Unset = UNSET
    sandbox: SandboxLimits | Unset = UNSET
    spend_hard_limit: SpendHardLimit | Unset = UNSET
    allowed_models: list[str] | None | Unset = UNSET
    max_request_cost_micros: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        channels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = self.channels.to_dict()

        low_balance_micros = self.low_balance_micros

        sandbox: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sandbox, Unset):
            sandbox = self.sandbox.to_dict()

        spend_hard_limit: dict[str, Any] | Unset = UNSET
        if not isinstance(self.spend_hard_limit, Unset):
            spend_hard_limit = self.spend_hard_limit.to_dict()

        allowed_models: list[str] | None | Unset
        if isinstance(self.allowed_models, Unset):
            allowed_models = UNSET
        elif isinstance(self.allowed_models, list):
            allowed_models = self.allowed_models

        else:
            allowed_models = self.allowed_models

        max_request_cost_micros = self.max_request_cost_micros

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if channels is not UNSET:
            field_dict["channels"] = channels
        if low_balance_micros is not UNSET:
            field_dict["low_balance_micros"] = low_balance_micros
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if spend_hard_limit is not UNSET:
            field_dict["spend_hard_limit"] = spend_hard_limit
        if allowed_models is not UNSET:
            field_dict["allowed_models"] = allowed_models
        if max_request_cost_micros is not UNSET:
            field_dict["max_request_cost_micros"] = max_request_cost_micros

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.limits_channels import LimitsChannels
        from ..models.sandbox_limits import SandboxLimits
        from ..models.spend_hard_limit import SpendHardLimit

        d = dict(src_dict)
        _channels = d.pop("channels", UNSET)
        channels: LimitsChannels | Unset
        if isinstance(_channels, Unset):
            channels = UNSET
        else:
            channels = LimitsChannels.from_dict(_channels)

        low_balance_micros = d.pop("low_balance_micros", UNSET)

        _sandbox = d.pop("sandbox", UNSET)
        sandbox: SandboxLimits | Unset
        if isinstance(_sandbox, Unset):
            sandbox = UNSET
        else:
            sandbox = SandboxLimits.from_dict(_sandbox)

        _spend_hard_limit = d.pop("spend_hard_limit", UNSET)
        spend_hard_limit: SpendHardLimit | Unset
        if isinstance(_spend_hard_limit, Unset):
            spend_hard_limit = UNSET
        else:
            spend_hard_limit = SpendHardLimit.from_dict(_spend_hard_limit)

        def _parse_allowed_models(data: object) -> list[str] | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, list):
                    raise TypeError()
                allowed_models_type_0 = cast(list[str], data)

                return allowed_models_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(list[str] | None | Unset, data)

        allowed_models = _parse_allowed_models(d.pop("allowed_models", UNSET))

        max_request_cost_micros = d.pop("max_request_cost_micros", UNSET)

        limits = cls(
            channels=channels,
            low_balance_micros=low_balance_micros,
            sandbox=sandbox,
            spend_hard_limit=spend_hard_limit,
            allowed_models=allowed_models,
            max_request_cost_micros=max_request_cost_micros,
        )

        return limits

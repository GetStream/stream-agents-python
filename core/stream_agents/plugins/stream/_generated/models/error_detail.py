from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.error_type import ErrorType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_context import ErrorContext
    from ..models.error_detail_exception_fields import ErrorDetailExceptionFields


T = TypeVar("T", bound="ErrorDetail")


@_attrs_define
class ErrorDetail:
    """
    Attributes:
        code (str): The code that identifies the failure. A program reads this code to select what to do. Each code has
            a section on https://getstream.io/agents/docs/api/errors/. A program must also accept a code that has no section
            on that page.
        doc_url (str): The URL of the section of the code on https://getstream.io/agents/docs/api/errors/.
        message (str): The text that tells a person what failed. The text can change, so a program must not read it. A
            program must read code.
        type_ (ErrorType): The kind of failure. Each type has one HTTP status: "invalid_request" 400, "authentication"
            401, "payment_required" 402, "permission" 403, "not_found" 404, "method_not_allowed" 405, "not_acceptable" 406,
            "conflict" 409, "gone" 410, "payload_too_large" 413, "unsupported_media_type" 415, "rate_limited" 429,
            "internal" 500, "unavailable" 503, "timeout" 504.
        context (ErrorContext | Unset):
        exception_fields (ErrorDetailExceptionFields | Unset): The fields of the request that caused the failure, with
            any code. Each key is the path of a field in the request JSON, with dots between the parts. An array index is a
            part, for example skills.0.name. The path of a query parameter starts with "query.", for example query.limit.
            Each value is a text to show at that field, usually a sentence for a person.
    """

    code: str
    doc_url: str
    message: str
    type_: ErrorType
    context: ErrorContext | Unset = UNSET
    exception_fields: ErrorDetailExceptionFields | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        doc_url = self.doc_url

        message = self.message

        type_ = self.type_.value

        context: dict[str, Any] | Unset = UNSET
        if not isinstance(self.context, Unset):
            context = self.context.to_dict()

        exception_fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.exception_fields, Unset):
            exception_fields = self.exception_fields.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "doc_url": doc_url,
                "message": message,
                "type": type_,
            }
        )
        if context is not UNSET:
            field_dict["context"] = context
        if exception_fields is not UNSET:
            field_dict["exception_fields"] = exception_fields

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.error_context import ErrorContext
        from ..models.error_detail_exception_fields import ErrorDetailExceptionFields

        d = dict(src_dict)
        code = d.pop("code")

        doc_url = d.pop("doc_url")

        message = d.pop("message")

        type_ = ErrorType._decode(d.pop("type"))

        _context = d.pop("context", UNSET)
        context: ErrorContext | Unset
        if isinstance(_context, Unset):
            context = UNSET
        else:
            context = ErrorContext.from_dict(_context)

        _exception_fields = d.pop("exception_fields", UNSET)
        exception_fields: ErrorDetailExceptionFields | Unset
        if isinstance(_exception_fields, Unset):
            exception_fields = UNSET
        else:
            exception_fields = ErrorDetailExceptionFields.from_dict(_exception_fields)

        error_detail = cls(
            code=code,
            doc_url=doc_url,
            message=message,
            type_=type_,
            context=context,
            exception_fields=exception_fields,
        )

        error_detail.additional_properties = d
        return error_detail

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

from app.support.errors import DomainError
from app.support.types import format_result, event_dict
from abc import ABC, abstractmethod
import json


class AuditFormatter(ABC):
    @abstractmethod
    def format(self, event):
        raise NotImplementedError


class TextAuditFormatter(AuditFormatter):
    def format(self, event):
        return f"{event.event_id}|{event.event_type}|{event.entity_id}"


class JsonAuditFormatter(AuditFormatter):
    def format(self, event):
        return json.dumps(event_dict(event), ensure_ascii=False)


class KeyValueAuditFormatter(AuditFormatter):
    def format(self, event):
        return (
            f"event={event.event_id};"
            f"type={event.event_type};"
            f"entity={event.entity_id}"
        )


class PrefixedAuditFormatter(AuditFormatter):
    """Метка применяется после форматирования; данные события неизменны."""

    def __init__(self, formatter, prefix):
        if not isinstance(formatter, AuditFormatter) or not isinstance(prefix, str):
            raise DomainError("INVALID_CONFIG")
        self._formatter = formatter
        self._prefix = prefix

    def format(self, event):
        result = format_result(self._formatter.format(event))
        return self._prefix + result


class RedactedAuditFormatter(AuditFormatter):
    def __init__(self, formatter, keys):
        if (not isinstance(formatter, AuditFormatter)
                or not isinstance(keys, (set, frozenset, list, tuple))
                or any(not isinstance(key, str) for key in keys)):
            raise DomainError("INVALID_CONFIG")
        self._formatter = formatter
        self._keys = frozenset(keys)

    def format(self, event):
        from app.domain.audit import AuditEvent

        details = event.details
        for key in self._keys:
            if key in details:
                details[key] = "***"
        redacted_event = AuditEvent(
            event.event_id,
            event.event_type,
            event.entity_id,
            event.timestamp,
            details,
        )
        return format_result(self._formatter.format(redacted_event))

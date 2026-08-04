"""Serializer helpers shared by contract-backed write APIs."""

from rest_framework import serializers


class RejectUnknownFieldsMixin:
    """Reject request keys that are not declared by the serializer.

    OpenAPI request schemas use ``additionalProperties: false``. DRF normally
    ignores extra keys, which can hide client mistakes and make the runtime
    behavior weaker than the contract.
    """

    def to_internal_value(self, data):
        if hasattr(data, 'keys'):
            unknown_fields = sorted(set(data.keys()) - set(self.fields))
            if unknown_fields:
                raise serializers.ValidationError(
                    {
                        'non_field_errors': [
                            f'不支持的字段：{unknown_fields}'
                        ]
                    }
                )
        return super().to_internal_value(data)

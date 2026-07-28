"""Output serializers for the student-facing, read-only projection."""

from rest_framework import serializers


class StudentHistoryQuerySerializer(serializers.Serializer):
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs):
        if (
            attrs.get('date_from')
            and attrs.get('date_to')
            and attrs['date_from'] > attrs['date_to']
        ):
            raise serializers.ValidationError(
                {'date_to': ['Must be on or after date_from.']}
            )
        return attrs

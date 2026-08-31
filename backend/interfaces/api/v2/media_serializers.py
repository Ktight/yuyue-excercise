from rest_framework import serializers

from apps.training.models import MediaReference


class V2MediaUploadSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=False)
    purpose = serializers.ChoiceField(choices=MediaReference.Purpose.choices)
    company_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class V2MediaAccessSerializer(serializers.Serializer):
    reference = serializers.CharField(read_only=True)
    purpose = serializers.ChoiceField(choices=MediaReference.Purpose.choices, read_only=True)
    state = serializers.ChoiceField(choices=MediaReference.State.choices, read_only=True)
    object_id = serializers.IntegerField(read_only=True, allow_null=True)
    content_type = serializers.CharField(read_only=True)
    file_size = serializers.IntegerField(read_only=True)
    access_url = serializers.CharField(read_only=True)
    thumbnail_access_url = serializers.CharField(read_only=True)
    expires_at = serializers.DateTimeField(read_only=True)

from rest_framework import serializers


class CoachCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    mobile = serializers.CharField(max_length=32)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    avatar = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)
    bio = serializers.CharField(required=False, allow_blank=True)


class CoachPatchSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    avatar = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)
    bio = serializers.CharField(required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=("active", "disabled"), required=False)
    account_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class CoachCredentialsSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class MemberCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    avatar = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)
    training_goal = serializers.CharField(required=False, allow_blank=True)
    current_condition = serializers.CharField(required=False, allow_blank=True)
    precautions = serializers.CharField(required=False, allow_blank=True)


class MemberPatchSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=False)
    avatar = serializers.CharField(max_length=1024, required=False, allow_blank=True)
    contact = serializers.CharField(max_length=100, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=("active", "disabled"), required=False)
    account_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class TrainingProfilePatchSerializer(serializers.Serializer):
    training_goal = serializers.CharField(required=False, allow_blank=True)
    current_condition = serializers.CharField(required=False, allow_blank=True)
    precautions = serializers.CharField(required=False, allow_blank=True)


class CoachAssignmentSerializer(serializers.Serializer):
    coach_id = serializers.IntegerField(min_value=1)


class MemberRegistrationApplicationCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    mobile = serializers.CharField(max_length=32)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


def serialize_coach(coach) -> dict:
    return {
        "id": str(coach.id),
        "account_id": str(coach.account_id) if coach.account_id is not None else None,
        "name": coach.name,
        "avatar": coach.avatar,
        "contact": coach.contact,
        "bio": coach.bio,
        "status": coach.status,
    }


def serialize_member(member) -> dict:
    return {
        "id": str(member.id),
        "account_id": str(member.account_id) if member.account_id is not None else None,
        "current_coach_id": (
            str(member.current_coach_id)
            if member.current_coach_id is not None
            else None
        ),
        "name": member.name,
        "avatar": member.avatar,
        "contact": member.contact,
        "training_goal": member.training_goal,
        "current_condition": member.current_condition,
        "precautions": member.precautions,
        "status": member.status,
    }


def serialize_member_registration_application(application) -> dict:
    return {
        "id": str(application.id),
        "name": application.name,
        "mobile": application.mobile,
        "status": application.status,
        "created_at": application.created_at,
        "reviewed_at": application.reviewed_at,
        "created_member_id": (
            str(application.created_member_id)
            if application.created_member_id is not None
            else None
        ),
    }

"""Reusable validators shared by backend domain modules."""

from django.core.validators import RegexValidator


PHONE_REGEX = r'^1[3-9][0-9]{9}$'
PHONE_VALIDATOR = RegexValidator(PHONE_REGEX, '手机号格式不正确')

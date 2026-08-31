import re
import uuid

from django.core.exceptions import ValidationError
from django.db import models


_WEEKDAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


def validate_weekly_business_hours(value: object) -> None:
    if not isinstance(value, dict) or set(value) != set(_WEEKDAY_KEYS):
        raise ValidationError("每周营业时段必须按 mon 到 sun 提供七天数据。")
    for weekday in _WEEKDAY_KEYS:
        intervals = value[weekday]
        if not isinstance(intervals, list):
            raise ValidationError(f"{weekday} 的营业时段必须是列表。")
        previous_end = None
        for interval in intervals:
            if not isinstance(interval, dict) or set(interval) != {"start", "end"}:
                raise ValidationError(f"{weekday} 的营业时段只能包含 start 和 end。")
            start, end = interval["start"], interval["end"]
            if not isinstance(start, str) or not isinstance(end, str) or not _TIME_RE.fullmatch(start) or not _TIME_RE.fullmatch(end):
                raise ValidationError(f"{weekday} 的时间必须使用 HH:MM。")
            if start >= end:
                raise ValidationError(f"{weekday} 的营业时段必须满足 start < end。")
            if previous_end is not None and start < previous_end:
                raise ValidationError(f"{weekday} 的营业时段必须升序且不重叠。")
            previous_end = end


def default_weekly_business_hours() -> dict[str, list[dict[str, str]]]:
    return {weekday: [] for weekday in _WEEKDAY_KEYS}


class Company(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "启用"
        DISABLED = "disabled", "停用"

    name = models.CharField(max_length=200, unique=True)
    registration_slug = models.SlugField(max_length=80, unique=True)
    contact_name = models.CharField(max_length=100)
    contact_mobile = models.CharField(max_length=32)
    contract_starts_on = models.DateField()
    contract_ends_on = models.DateField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DISABLED)
    first_activated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(contract_starts_on__lte=models.F("contract_ends_on")),
                name="venues_company_contract_order",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="venues_company_status_valid",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if self.pk:
            original_slug = type(self).objects.filter(pk=self.pk).values_list("registration_slug", flat=True).first()
            if original_slug is not None and self.registration_slug != original_slug:
                raise ValidationError({"registration_slug": "租户注册标识创建后不可修改。"})
        if not self.registration_slug:
            self.registration_slug = f"company-{uuid.uuid4().hex[:16]}"
        if self.status == self.Status.ACTIVE and self.first_activated_at is None:
            from django.utils import timezone

            self.first_activated_at = timezone.now()
        return super().save(*args, **kwargs)


class Store(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "启用"
        DISABLED = "disabled", "停用"

    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="stores")
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=500)
    contact_mobile = models.CharField(max_length=32, blank=True, default="")
    business_hours = models.CharField(max_length=200, blank=True, default="")
    weekly_business_hours = models.JSONField(default=default_weekly_business_hours, validators=[validate_weekly_business_hours])
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["company", "name"], name="venues_store_company_name_uniq"),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="venues_store_status_valid",
            ),
        ]
        indexes = [models.Index(fields=["company", "status"], name="venues_store_tenant_idx")]

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        validate_weekly_business_hours(self.weekly_business_hours)


class Room(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "启用"
        DISABLED = "disabled", "停用"

    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="rooms")
    name = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField()
    facilities = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["store", "name"], name="venues_room_store_name_uniq"),
            models.CheckConstraint(condition=models.Q(capacity__gt=0), name="venues_room_capacity_positive"),
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="venues_room_status_valid",
            ),
        ]
        indexes = [models.Index(fields=["store", "status"], name="venues_room_store_idx")]

    @property
    def company_id(self) -> int:
        return self.store.company_id

    def __str__(self) -> str:
        return self.name

    def clean(self) -> None:
        super().clean()
        if not isinstance(self.facilities, list):
            raise ValidationError({"facilities": "设施必须是字符串列表。"})
        normalized = []
        for item in self.facilities:
            if not isinstance(item, str) or not item.strip():
                raise ValidationError({"facilities": "设施名称不能为空。"})
            normalized.append(item.strip())
        if len(normalized) != len(set(normalized)):
            raise ValidationError({"facilities": "设施名称不能重复。"})
        self.facilities = normalized


class Venue(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "正常"
        DISABLED = "disabled", "停用"

    name = models.CharField(max_length=200)
    image = models.CharField(max_length=1024, blank=True, default="")
    address = models.CharField(max_length=500)
    location_info = models.CharField(max_length=500, blank=True, default="")
    contact = models.CharField(max_length=100, blank=True, default="")
    status = models.CharField(max_length=16, choices=Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["active", "disabled"]),
                name="venues_venue_status_valid",
            )
        ]
        indexes = [
            models.Index(fields=["status"], name="venues_venue_status_idx")
        ]

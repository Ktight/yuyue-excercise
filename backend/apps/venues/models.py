from django.db import models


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

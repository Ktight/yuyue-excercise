"""Durable background jobs backed by PostgreSQL (no external broker required)."""

from django.db import models
from django.db.models import Q
from django.utils import timezone


class BackgroundJob(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_RUNNING = 'running'
    STATUS_SUCCEEDED = 'succeeded'
    STATUS_FAILED = 'failed'
    STATUS_DEAD = 'dead'
    STATUS_CHOICES = (
        (STATUS_PENDING, '待处理'),
        (STATUS_RUNNING, '处理中'),
        (STATUS_SUCCEEDED, '成功'),
        (STATUS_FAILED, '失败可重试'),
        (STATUS_DEAD, '终止'),
    )

    kind = models.CharField(max_length=64, db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=16,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
        db_index=True,
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    run_after = models.DateTimeField(default=timezone.now, db_index=True)
    locked_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    idempotency_key = models.CharField(
        max_length=191,
        blank=True,
        default='',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'background_jobs'
        ordering = ['run_after', 'id']
        indexes = [
            models.Index(
                fields=['status', 'run_after'],
                name='bgjob_status_run_after_idx',
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['kind', 'idempotency_key'],
                condition=~Q(idempotency_key=''),
                name='unique_background_job_kind_idempotency',
            ),
        ]

    def __str__(self):
        return f'{self.kind}:{self.id}:{self.status}'

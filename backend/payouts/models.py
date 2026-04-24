from django.db import models
from merchants.models import Merchant


class Payout(models.Model):
    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    )

    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE
    )

    amount_paise = models.BigIntegerField()

    bank_account_id = models.CharField(max_length=120)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    attempt_count = models.IntegerField(default=0)

    processing_started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    next_retry_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Payout #{self.id} - {self.status}"


class IdempotencyKey(models.Model):
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.CASCADE
    )

    key = models.CharField(max_length=255)

    response_data = models.JSONField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        unique_together = ("merchant", "key")

    def __str__(self):
        return self.key
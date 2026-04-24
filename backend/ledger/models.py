from django.db import models
from merchants.models import Merchant

class LedgerEntry(models.Model):
    ENTRY_TYPES = (
        ("credit", "Credit"),
        ("debit", "Debit"),
        ("hold", "Hold"),
        ("release", "Release"),
    )

    merchant = models.ForeignKey(Merchant, on_delete=models.CASCADE)
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPES)
    amount_paise = models.BigIntegerField()
    reference = models.CharField(max_length=120, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.merchant.name} - {self.entry_type}"
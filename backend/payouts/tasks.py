import random
from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.utils import timezone

from payouts.models import Payout
from ledger.models import LedgerEntry


@shared_task
def process_payout(payout_id):
    try:
        payout = Payout.objects.get(id=payout_id)

        # Only pending payouts can start
        if payout.status != "pending":
            return

        payout.status = "processing"
        payout.processing_started_at = timezone.now()
        payout.attempt_count += 1
        payout.save()

        rand = random.randint(1, 100)

        # 70% Success
        if rand <= 70:
            with transaction.atomic():
                payout.status = "completed"
                payout.save()

                LedgerEntry.objects.create(
                    merchant=payout.merchant,
                    entry_type="debit",
                    amount_paise=payout.amount_paise,
                    reference=f"payout-{payout.id}"
                )

        # 20% Failed
        elif rand <= 90:
            with transaction.atomic():
                payout.status = "failed"
                payout.save()

                LedgerEntry.objects.create(
                    merchant=payout.merchant,
                    entry_type="release",
                    amount_paise=payout.amount_paise,
                    reference=f"refund-{payout.id}"
                )

        # 10% Stuck in processing
        else:
            payout.next_retry_at = timezone.now() + timedelta(seconds=30)
            payout.save()

    except Exception as e:
        print("Payout Error:", e)


@shared_task
def retry_stuck_payouts():
    stuck_payouts = Payout.objects.filter(
        status="processing",
        next_retry_at__lte=timezone.now()
    )

    for payout in stuck_payouts:

        # max 3 attempts
        if payout.attempt_count >= 3:
            with transaction.atomic():
                payout.status = "failed"
                payout.save()

                LedgerEntry.objects.create(
                    merchant=payout.merchant,
                    entry_type="release",
                    amount_paise=payout.amount_paise,
                    reference=f"retry-refund-{payout.id}"
                )

        else:
            payout.status = "pending"
            payout.save()

            process_payout.delay(payout.id)
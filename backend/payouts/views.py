from django.db import transaction
from django.db.models import Sum
from rest_framework.views import APIView
from rest_framework.response import Response

from merchants.models import Merchant
from ledger.models import LedgerEntry
from payouts.models import Payout, IdempotencyKey
from payouts.tasks import process_payout


class CreatePayoutView(APIView):

    def post(self, request):
        try:
            merchant_id = request.data.get("merchant_id")
            amount = int(request.data.get("amount_paise", 0))
            bank_account_id = request.data.get("bank_account_id")

            idem_key = request.headers.get("Idempotency-Key")

            if not idem_key:
                return Response(
                    {"error": "Missing Idempotency-Key"},
                    status=400
                )

            with transaction.atomic():

                merchant = Merchant.objects.select_for_update().get(
                    id=merchant_id
                )

                old = IdempotencyKey.objects.filter(
                    merchant=merchant,
                    key=idem_key
                ).first()

                if old:
                    return Response(old.response_data, status=200)

                credit = LedgerEntry.objects.filter(
                    merchant=merchant,
                    entry_type__in=["credit", "release"]
                ).aggregate(total=Sum("amount_paise"))["total"] or 0

                debit = LedgerEntry.objects.filter(
                    merchant=merchant,
                    entry_type__in=["debit", "hold"]
                ).aggregate(total=Sum("amount_paise"))["total"] or 0

                available = credit - debit

                if amount > available:
                    return Response(
                        {"error": "Insufficient balance"},
                        status=400
                    )

                payout = Payout.objects.create(
                    merchant=merchant,
                    amount_paise=amount,
                    bank_account_id=bank_account_id,
                    status="pending"
                )

                LedgerEntry.objects.create(
                    merchant=merchant,
                    entry_type="hold",
                    amount_paise=amount,
                    reference=f"payout-{payout.id}"
                )

                data = {
                    "success": True,
                    "payout_id": payout.id,
                    "status": payout.status
                }

                IdempotencyKey.objects.create(
                    merchant=merchant,
                    key=idem_key,
                    response_data=data
                )

                process_payout.delay(payout.id)

                return Response(data, status=201)

        except Exception as e:
            return Response({"error": str(e)}, status=400)


class DashboardView(APIView):

    def get(self, request, merchant_id):
        merchant = Merchant.objects.get(id=merchant_id)

        credit = LedgerEntry.objects.filter(
            merchant=merchant,
            entry_type__in=["credit", "release"]
        ).aggregate(total=Sum("amount_paise"))["total"] or 0

        debit = LedgerEntry.objects.filter(
            merchant=merchant,
            entry_type__in=["debit", "hold"]
        ).aggregate(total=Sum("amount_paise"))["total"] or 0

        held = LedgerEntry.objects.filter(
            merchant=merchant,
            entry_type="hold"
        ).aggregate(total=Sum("amount_paise"))["total"] or 0

        available = credit - debit

        return Response({
            "available": available,
            "held": held
        })


class HistoryView(APIView):

    def get(self, request, merchant_id):
        payouts = Payout.objects.filter(
            merchant_id=merchant_id
        ).order_by("-id").values(
            "id",
            "amount_paise",
            "status",
            "attempt_count",
            "created_at"
        )

        return Response(list(payouts))
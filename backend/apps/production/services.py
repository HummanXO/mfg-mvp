import hashlib
import logging
import math
from datetime import timedelta

import requests
from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from .models import EventLog, NotificationLog

logger = logging.getLogger(__name__)


def log_event(actor, action, entity, metadata=None):
    EventLog.objects.create(
        actor=actor,
        action=action,
        entity_type=entity.__class__.__name__,
        entity_id=str(entity.pk),
        metadata=metadata or {},
    )


def send_telegram_message(chat_id: str, text: str) -> bool:
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not token or not chat_id:
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": text})
        resp.raise_for_status()
        return True
    except Exception as exc:  # pragma: no cover - network side
        logger.warning("Telegram send failed: %s", exc)
        return False


def notify_once(fingerprint: str, user, message: str):
    if NotificationLog.objects.filter(fingerprint=fingerprint).exists():
        return
    chat_id = getattr(getattr(user, "profile", None), "telegram_chat_id", None)
    NotificationLog.objects.create(fingerprint=fingerprint, recipient=user, chat_id=chat_id, message=message)
    send_telegram_message(chat_id, message)


def make_fingerprint(*parts):
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def calculate_eta(lot):
    today = timezone.now().date()
    machining = lot.stages.filter(key="machining").first()
    if not machining:
        eta_date = lot.external_deadline
        risk_state = "green"
        return eta_date, risk_state

    total_good = machining.daily_outputs.aggregate(total=Sum("qty_good"))['total'] or 0
    remaining_qty = max(lot.qty_plan - total_good, 0)

    last_three = list(machining.daily_outputs.order_by("-date").values_list("qty_good", flat=True)[:3])
    if last_three:
        effective_rate = sum(last_three) / len(last_three)
    else:
        effective_rate = machining.rate_per_day or 1

    days_machining_left = machining.setup_days + math.ceil(remaining_qty / max(effective_rate, 1))

    days_other_left = machining.lot.stages.filter(order__gt=machining.order).exclude(status="done").aggregate(
        total=models.Sum("plan_duration_days")
    )["total"] or 0

    eta_date = today + timedelta(days=int(days_machining_left + days_other_left))

    risk_state = "green"
    if lot.external_deadline and eta_date > lot.external_deadline:
        risk_state = "red"
    if lot.internal_deadline and eta_date > lot.internal_deadline:
        risk_state = "red"
    blocked_overdue = lot.stages.filter(status="blocked", updated_at__lt=timezone.now() - timedelta(days=1)).exists()
    overdue_blockers = lot.tasks.filter(is_blocker=True, status__in=["open", "in_progress"], due_date__lt=today).exists()
    if blocked_overdue or overdue_blockers:
        risk_state = "red"

    return eta_date, risk_state

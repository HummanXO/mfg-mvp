from celery import shared_task
from django.contrib.auth.models import Group
from django.utils import timezone

from .models import Lot, Stage
from .services import make_fingerprint, notify_once


@shared_task
def notify_stage_blocked_async(stage_id):
    stage = Stage.objects.select_related("owner", "lot").get(id=stage_id)
    message = f"Stage {stage.name} for lot {stage.lot.code} is BLOCKED"
    if stage.owner:
        fp = make_fingerprint("stage_blocked", str(stage.id), str(stage.owner_id))
        notify_once(fp, stage.owner, message)
    for user in _manager_users():
        fp = make_fingerprint("stage_blocked_mgr", str(stage.id), str(user.id))
        notify_once(fp, user, message)


@shared_task
def notify_stage_done_async(stage_id):
    stage = Stage.objects.select_related("lot").get(id=stage_id)
    next_stage = stage.lot.stages.filter(order__gt=stage.order).order_by("order").first()
    message = f"Stage {stage.name} for lot {stage.lot.code} marked DONE"
    if next_stage and next_stage.owner:
        fp = make_fingerprint("stage_next", str(next_stage.id), str(next_stage.owner_id))
        notify_once(fp, next_stage.owner, f"Next stage ready: {next_stage.name} for {stage.lot.code}")
    for user in _manager_users():
        fp = make_fingerprint("stage_done_mgr", str(stage.id), str(user.id))
        notify_once(fp, user, message)


@shared_task
def notify_eta_red_async(lot_id):
    lot = Lot.objects.get(id=lot_id)
    message = f"ETA risk RED for lot {lot.code}. ETA {lot.eta_date}"
    for user in _manager_users():
        fp = make_fingerprint("eta_red", str(lot.id), str(user.id))
        notify_once(fp, user, message)


@shared_task
def missing_daily_output_reminder():
    today = timezone.now().date()
    for stage in Stage.objects.filter(key="machining").exclude(daily_outputs__date=today):
        message = f"No daily output for {stage.lot.code} / {stage.name} today"
        if stage.owner:
            fp = make_fingerprint("daily_missing", str(stage.id), str(stage.owner_id), today.isoformat())
            notify_once(fp, stage.owner, message)
        for user in _manager_users():
            fp = make_fingerprint("daily_missing_mgr", str(stage.id), str(user.id), today.isoformat())
            notify_once(fp, user, message)


def _manager_users():
    try:
        group = Group.objects.get(name="manager")
        return group.user_set.all()
    except Group.DoesNotExist:
        return []

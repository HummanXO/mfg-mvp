from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import DailyOutput, Lot, Stage, STAGE_TEMPLATES


@receiver(post_save, sender=Lot)
def create_default_stages(sender, instance, created, **kwargs):
    if created and not instance.stages.exists():
        for template in STAGE_TEMPLATES:
            Stage.objects.create(
                lot=instance,
                key=template["key"],
                name=template["name"],
                order=template["order"],
                plan_duration_days=template.get("plan_duration_days", 1),
                setup_days=template.get("setup_days", 0),
                rate_per_day=template.get("rate_per_day", 0),
            )
    instance.recalc_eta()


@receiver(post_save, sender=Stage)
def stage_changed(sender, instance, **kwargs):
    instance.lot.recalc_eta()


@receiver(post_save, sender=DailyOutput)
def output_saved(sender, instance, created, **kwargs):
    instance.stage.lot.recalc_eta()

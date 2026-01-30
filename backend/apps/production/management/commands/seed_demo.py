from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand

from apps.production.models import Lot

User = get_user_model()


class Command(BaseCommand):
    help = "Seed demo data"

    def handle(self, *args, **options):
        manager_group, _ = Group.objects.get_or_create(name="manager")
        operator_group, _ = Group.objects.get_or_create(name="operator")

        manager, _ = User.objects.get_or_create(username="manager", defaults={"email": "manager@example.com"})
        manager.set_password("manager")
        manager.save()
        manager.groups.add(manager_group)

        op1, _ = User.objects.get_or_create(username="operator1", defaults={"email": "op1@example.com"})
        op1.set_password("operator1")
        op1.save()
        op1.groups.add(operator_group)

        op2, _ = User.objects.get_or_create(username="operator2", defaults={"email": "op2@example.com"})
        op2.set_password("operator2")
        op2.save()
        op2.groups.add(operator_group)

        lot, created = Lot.objects.get_or_create(
            code="229-001",
            defaults={
                "qty_plan": 100,
                "external_deadline": date(2026, 11, 30),
                "internal_deadline": date(2026, 10, 31),
                "priority": "high",
            },
        )
        if created:
            machining = lot.stages.get(key="machining")
            machining.setup_days = 1
            machining.rate_per_day = 5
            machining.plan_duration_days = 5
            machining.owner = op1
            machining.save()
            first_stage = lot.stages.get(order=1)
            first_stage.owner = op1
            first_stage.save()
            self.stdout.write(self.style.SUCCESS("Seed data created."))
        else:
            self.stdout.write("Seed data already present.")

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.production.models import DailyOutput, Lot

User = get_user_model()


class RuleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="user")

    def test_stage_block_requires_blocker(self):
        lot = Lot.objects.create(code="LOT1", qty_plan=10, external_deadline=date.today() + timedelta(days=5))
        stage = lot.stages.get(key="machining")
        stage.status = "blocked"
        with self.assertRaises(ValidationError):
            stage.full_clean()

    def test_daily_output_unique(self):
        lot = Lot.objects.create(code="LOT2", qty_plan=10, external_deadline=date.today() + timedelta(days=5))
        stage = lot.stages.get(key="machining")
        DailyOutput.objects.create(stage=stage, date=date.today(), qty_good=5, created_by=self.user)
        with transaction.atomic(), self.assertRaises(IntegrityError):
            DailyOutput.objects.create(stage=stage, date=date.today(), qty_good=3, created_by=self.user)

    def test_eta_turns_red_when_late(self):
        lot = Lot.objects.create(code="LOT3", qty_plan=100, external_deadline=date.today() + timedelta(days=1))
        stage = lot.stages.get(key="machining")
        stage.setup_days = 1
        stage.rate_per_day = 1
        stage.save()
        lot.recalc_eta()
        self.assertEqual(lot.risk_state, "red")

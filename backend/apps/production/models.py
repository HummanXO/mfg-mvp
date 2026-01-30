import math
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Avg, Sum
from django.utils import timezone

from apps.core.models import TimeStampedModel

User = get_user_model()

PRIORITY_CHOICES = (
    ("low", "Low"),
    ("normal", "Normal"),
    ("high", "High"),
)

RISK_CHOICES = (
    ("green", "Green"),
    ("yellow", "Yellow"),
    ("red", "Red"),
)

STAGE_STATUS_CHOICES = (
    ("not_started", "Not started"),
    ("ready", "Ready"),
    ("in_progress", "In progress"),
    ("blocked", "Blocked"),
    ("done", "Done"),
    ("skipped", "Skipped"),
)

TASK_STATUS_CHOICES = (
    ("open", "Open"),
    ("in_progress", "In progress"),
    ("done", "Done"),
    ("cancelled", "Cancelled"),
)

TASK_CATEGORY_CHOICES = (
    ("material", "Material"),
    ("tooling", "Tooling"),
    ("machine", "Machine"),
    ("quality", "Quality"),
    ("logistics", "Logistics"),
    ("facility", "Facility"),
    ("other", "Other"),
)

STAGE_TEMPLATES = [
    {"key": "material", "name": "Material", "order": 1, "plan_duration_days": 1},
    {"key": "tooling", "name": "Tooling", "order": 2, "plan_duration_days": 1},
    {
        "key": "machining",
        "name": "Machining",
        "order": 3,
        "plan_duration_days": 3,
        "setup_days": 0,
        "rate_per_day": 0,
    },
    {"key": "qc_pre", "name": "OTK (pre)", "order": 4, "plan_duration_days": 1},
    {"key": "galvanic", "name": "Galvanic", "order": 5, "plan_duration_days": 2},
    {"key": "qc_post", "name": "OTK (post)", "order": 6, "plan_duration_days": 1},
    {"key": "packaging", "name": "Packaging", "order": 7, "plan_duration_days": 1},
    {"key": "shipping", "name": "Shipping", "order": 8, "plan_duration_days": 1},
]

DEVIATION_REASON_CHOICES = (
    ("machine", "Machine"),
    ("tooling", "Tooling"),
    ("material", "Material"),
    ("setup", "Setup"),
    ("personnel", "Personnel"),
    ("external", "External"),
    ("quality", "Quality"),
    ("other", "Other"),
)


class Lot(TimeStampedModel):
    code = models.CharField(max_length=64, unique=True)
    qty_plan = models.PositiveIntegerField()
    external_deadline = models.DateField()
    internal_deadline = models.DateField(blank=True, null=True)
    priority = models.CharField(max_length=12, choices=PRIORITY_CHOICES, default="normal")
    parent = models.ForeignKey("self", null=True, blank=True, related_name="children", on_delete=models.SET_NULL)
    eta_date = models.DateField(null=True, blank=True)
    risk_state = models.CharField(max_length=12, choices=RISK_CHOICES, default="green")

    def __str__(self):
        return self.code

    def machining_stage(self):
        return self.stages.filter(key="machining").first()

    def recalc_eta(self):
        prev_risk = self.risk_state
        from .services import calculate_eta  # lazy import to avoid cycles
        from .tasks import notify_eta_red_async

        self.eta_date, self.risk_state = calculate_eta(self)
        self.save(update_fields=["eta_date", "risk_state", "updated_at"])
        if self.risk_state == "red" and prev_risk != "red":
            notify_eta_red_async.delay(self.id)


class Stage(TimeStampedModel):
    lot = models.ForeignKey(Lot, related_name="stages", on_delete=models.CASCADE)
    key = models.CharField(max_length=32)
    name = models.CharField(max_length=128)
    order = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STAGE_STATUS_CHOICES, default="not_started")
    owner = models.ForeignKey(User, null=True, blank=True, related_name="owned_stages", on_delete=models.SET_NULL)
    plan_duration_days = models.PositiveIntegerField(default=1)
    setup_days = models.PositiveIntegerField(default=0)
    rate_per_day = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ("lot", "key")
        ordering = ["order"]

    def __str__(self):
        return f"{self.lot.code} - {self.name}"

    def clean(self):
        if self.status == "blocked" and not self.tasks.filter(is_blocker=True).exists():
            raise ValidationError("Blocked stage requires at least one blocker task.")
        if self.status == "done" and self.tasks.filter(is_blocker=True).exclude(status__in=["done", "cancelled"]).exists():
            raise ValidationError("Cannot mark stage done with open blocker tasks.")


class Task(TimeStampedModel):
    lot = models.ForeignKey(Lot, null=True, blank=True, related_name="tasks", on_delete=models.CASCADE)
    stage = models.ForeignKey(Stage, null=True, blank=True, related_name="tasks", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assignee = models.ForeignKey(User, null=True, blank=True, related_name="tasks", on_delete=models.SET_NULL)
    status = models.CharField(max_length=16, choices=TASK_STATUS_CHOICES, default="open")
    is_blocker = models.BooleanField(default=False)
    due_date = models.DateField(null=True, blank=True)
    category = models.CharField(max_length=32, choices=TASK_CATEGORY_CHOICES, default="other")
    created_by = models.ForeignKey(User, null=True, blank=True, related_name="created_tasks", on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        if self.stage and self.lot and self.stage.lot_id != self.lot_id:
            raise ValidationError("Stage lot mismatch.")
        if self.stage and not self.lot:
            self.lot = self.stage.lot

    def __str__(self):
        return self.title


class Comment(TimeStampedModel):
    author = models.ForeignKey(User, related_name="comments", on_delete=models.CASCADE)
    body = models.TextField()
    lot = models.ForeignKey(Lot, null=True, blank=True, related_name="comments", on_delete=models.CASCADE)
    stage = models.ForeignKey(Stage, null=True, blank=True, related_name="comments", on_delete=models.CASCADE)
    task = models.ForeignKey(Task, null=True, blank=True, related_name="comments", on_delete=models.CASCADE)
    mentions = models.ManyToManyField(User, blank=True, related_name="mentioned_in")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Comment by {self.author}"


class DailyOutput(TimeStampedModel):
    stage = models.ForeignKey(Stage, related_name="daily_outputs", on_delete=models.CASCADE)
    date = models.DateField(default=date.today)
    qty_good = models.PositiveIntegerField(default=0)
    qty_scrap = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(User, null=True, blank=True, related_name="daily_outputs", on_delete=models.SET_NULL)

    class Meta:
        unique_together = ("stage", "date")
        ordering = ["-date"]

    def clean(self):
        if self.qty_good == 0 and self.qty_scrap == 0:
            raise ValidationError("Provide good or scrap quantity.")


class Deviation(TimeStampedModel):
    daily_output = models.OneToOneField(DailyOutput, related_name="deviation", on_delete=models.CASCADE)
    reason_code = models.CharField(max_length=32, choices=DEVIATION_REASON_CHOICES)
    comment = models.TextField()
    downtime_minutes = models.PositiveIntegerField(null=True, blank=True)
    created_by = models.ForeignKey(User, null=True, blank=True, related_name="deviations", on_delete=models.SET_NULL)

    def clean(self):
        if self.reason_code == "other" and not self.comment:
            raise ValidationError("Comment is required for other reason.")


class EventLog(TimeStampedModel):
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=128)
    entity_type = models.CharField(max_length=64)
    entity_id = models.CharField(max_length=64)
    metadata = models.JSONField(default=dict)

    class Meta:
        ordering = ["-created_at"]


class NotificationLog(TimeStampedModel):
    fingerprint = models.CharField(max_length=128, unique=True)
    recipient = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    chat_id = models.CharField(max_length=64, blank=True, null=True)
    message = models.TextField()

    class Meta:
        ordering = ["-created_at"]

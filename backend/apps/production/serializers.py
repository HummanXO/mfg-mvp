from django.utils import timezone
from rest_framework import serializers

from apps.core.models import UserProfile

from .models import (
    Comment,
    DailyOutput,
    Deviation,
    EventLog,
    Lot,
    NotificationLog,
    Stage,
    Task,
)
from .services import log_event, make_fingerprint, notify_once
from .tasks import notify_stage_blocked_async, notify_stage_done_async


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = UserProfile
        fields = ["id", "username", "telegram_chat_id"]


class StageSerializer(serializers.ModelSerializer):
    owner_username = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = Stage
        fields = [
            "id",
            "lot",
            "key",
            "name",
            "order",
            "status",
            "owner",
            "owner_username",
            "plan_duration_days",
            "setup_days",
            "rate_per_day",
        ]
        read_only_fields = ("lot", "key", "name", "order")

    def validate(self, attrs):
        instance = self.instance
        new_status = attrs.get("status", instance.status if instance else None)
        if instance and new_status:
            if new_status == "blocked" and not instance.tasks.filter(is_blocker=True).exists():
                raise serializers.ValidationError("Blocked stage requires blocker task.")
            if new_status == "done" and instance.tasks.filter(is_blocker=True).exclude(status__in=["done", "cancelled"]).exists():
                raise serializers.ValidationError("Close blocker tasks first.")
        return attrs

    def update(self, instance, validated_data):
        prev_status = instance.status
        request = self.context.get("request")
        expected = request.headers.get("If-Unmodified-Since") if request else None
        if expected and instance.updated_at.isoformat() != expected:
            raise serializers.ValidationError("Stage was updated, please refresh.")
        instance = super().update(instance, validated_data)
        instance.full_clean()
        instance.save()
        if prev_status != instance.status:
            user = request.user if request else None
            log_event(user, f"stage_status_{instance.status}", instance, {"from": prev_status})
            if instance.status == "blocked":
                notify_stage_blocked_async.delay(instance.id)
            if instance.status == "done":
                notify_stage_done_async.delay(instance.id)
        return instance


class LotSerializer(serializers.ModelSerializer):
    stages = StageSerializer(many=True, read_only=True)

    class Meta:
        model = Lot
        fields = [
            "id",
            "code",
            "qty_plan",
            "external_deadline",
            "internal_deadline",
            "priority",
            "parent",
            "eta_date",
            "risk_state",
            "stages",
        ]
        read_only_fields = ("eta_date", "risk_state", "stages")

    def create(self, validated_data):
        request = self.context.get("request")
        lot = super().create(validated_data)
        if request:
            log_event(request.user, "lot_created", lot)
        return lot

    def update(self, instance, validated_data):
        request = self.context.get("request")
        instance = super().update(instance, validated_data)
        instance.recalc_eta()
        if request:
            log_event(request.user, "lot_updated", instance, {"fields": list(validated_data.keys())})
        return instance


class TaskSerializer(serializers.ModelSerializer):
    assignee_username = serializers.CharField(source="assignee.username", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id",
            "lot",
            "stage",
            "title",
            "description",
            "assignee",
            "assignee_username",
            "status",
            "is_blocker",
            "due_date",
            "category",
            "created_at",
        ]
        read_only_fields = ("created_at",)

    def validate(self, attrs):
        lot = attrs.get("lot") or (self.instance.lot if self.instance else None)
        stage = attrs.get("stage") or (self.instance.stage if self.instance else None)
        if stage and lot and stage.lot_id != lot.id:
            raise serializers.ValidationError("Stage must belong to lot")
        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        validated_data["created_by"] = request.user if request else None
        task = super().create(validated_data)
        if request:
            log_event(request.user, "task_created", task, {"lot": task.lot_id, "stage": task.stage_id})
        if task.assignee:
            fp = make_fingerprint("task_created", str(task.id), str(task.assignee_id))
            notify_once(fp, task.assignee, f"New task: {task.title}")
        return task

    def update(self, instance, validated_data):
        request = self.context.get("request")
        expected = request.headers.get("If-Unmodified-Since") if request else None
        if expected and instance.updated_at.isoformat() != expected:
            raise serializers.ValidationError("Task was updated, please refresh.")
        prev_assignee = instance.assignee
        prev_status = instance.status
        instance = super().update(instance, validated_data)
        if request:
            log_event(request.user, "task_updated", instance, {"fields": list(validated_data.keys())})
        if instance.assignee and instance.assignee != prev_assignee:
            fp = make_fingerprint("task_reassigned", str(instance.id), str(instance.assignee_id))
            notify_once(fp, instance.assignee, f"Task reassigned: {instance.title}")
        if instance.is_blocker and instance.status in ["done", "cancelled"] and prev_status != instance.status and instance.stage:
            instance.stage.lot.recalc_eta()
        return instance


class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source="author.username", read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "author",
            "author_username",
            "body",
            "lot",
            "stage",
            "task",
            "mentions",
            "created_at",
        ]
        read_only_fields = ("author", "created_at")

    def create(self, validated_data):
        request = self.context.get("request")
        validated_data["author"] = request.user
        comment = super().create(validated_data)
        log_event(request.user, "comment_created", comment, {"lot": comment.lot_id, "stage": comment.stage_id, "task": comment.task_id})
        for user in comment.mentions.all():
            fp = make_fingerprint("mention", str(comment.id), str(user.id))
            notify_once(fp, user, f"You were mentioned: {comment.body[:120]}")
        return comment


class DailyOutputSerializer(serializers.ModelSerializer):
    deviation_reason_code = serializers.CharField(write_only=True, required=False)
    deviation_comment = serializers.CharField(write_only=True, required=False)
    downtime_minutes = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = DailyOutput
        fields = [
            "id",
            "stage",
            "date",
            "qty_good",
            "qty_scrap",
            "created_at",
            "deviation_reason_code",
            "deviation_comment",
            "downtime_minutes",
        ]
        read_only_fields = ("created_at", "stage")

    def validate(self, attrs):
        stage = self.context.get("stage") or attrs.get("stage") or (self.instance.stage if self.instance else None)
        qty_good = attrs.get("qty_good", self.instance.qty_good if self.instance else 0)
        if stage and stage.key == "machining" and qty_good < stage.rate_per_day:
            if not attrs.get("deviation_reason_code"):
                raise serializers.ValidationError("Reason required when qty below plan.")
            if not attrs.get("deviation_comment"):
                raise serializers.ValidationError("Comment required when qty below plan.")
        return attrs

    def create(self, validated_data):
        stage = self.context.get("stage")
        request = self.context.get("request")
        deviation_reason = validated_data.pop("deviation_reason_code", None)
        deviation_comment = validated_data.pop("deviation_comment", None)
        downtime = validated_data.pop("downtime_minutes", None)
        validated_data["stage"] = stage
        validated_data["created_by"] = request.user
        output = super().create(validated_data)
        if deviation_reason:
            Deviation.objects.create(
                daily_output=output,
                reason_code=deviation_reason,
                comment=deviation_comment or "",
                downtime_minutes=downtime,
                created_by=request.user,
            )
        log_event(request.user, "daily_output", output, {"qty_good": output.qty_good})
        return output


class DeviationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deviation
        fields = ["id", "daily_output", "reason_code", "comment", "downtime_minutes", "created_at"]
        read_only_fields = ("daily_output", "created_at")


class EventLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = EventLog
        fields = ["id", "actor_username", "action", "entity_type", "entity_id", "metadata", "created_at"]


class NotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "fingerprint", "chat_id", "created_at"]


class TimelineEntrySerializer(serializers.Serializer):
    type = serializers.CharField()
    id = serializers.IntegerField()
    title = serializers.CharField(allow_blank=True)
    body = serializers.CharField(allow_blank=True)
    created_at = serializers.DateTimeField()
    meta = serializers.DictField()

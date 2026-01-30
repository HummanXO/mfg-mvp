from django.contrib import admin

from .models import Comment, DailyOutput, Deviation, EventLog, Lot, NotificationLog, Stage, Task


class StageInline(admin.TabularInline):
    model = Stage
    extra = 0


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ("code", "qty_plan", "priority", "external_deadline", "eta_date", "risk_state")
    inlines = [StageInline]


@admin.register(Stage)
class StageAdmin(admin.ModelAdmin):
    list_display = ("lot", "name", "status", "owner", "order", "plan_duration_days")
    list_filter = ("status", "key")


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "lot", "stage", "assignee", "status", "is_blocker")
    list_filter = ("status", "is_blocker", "category")
    search_fields = ("title", "description")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("author", "lot", "stage", "task", "created_at")


@admin.register(DailyOutput)
class DailyOutputAdmin(admin.ModelAdmin):
    list_display = ("stage", "date", "qty_good", "qty_scrap")


@admin.register(Deviation)
class DeviationAdmin(admin.ModelAdmin):
    list_display = ("daily_output", "reason_code", "downtime_minutes")


@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ("action", "entity_type", "entity_id", "actor", "created_at")
    readonly_fields = ("metadata",)


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("fingerprint", "recipient", "chat_id", "created_at")

from datetime import datetime

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Comment, DailyOutput, Deviation, EventLog, Lot, Stage, Task
from .permissions import IsManagerOrReadOnly
from .serializers import (
    CommentSerializer,
    DailyOutputSerializer,
    DeviationSerializer,
    EventLogSerializer,
    LotSerializer,
    StageSerializer,
    TaskSerializer,
    TimelineEntrySerializer,
)
from .services import log_event


class LotViewSet(viewsets.ModelViewSet):
    queryset = Lot.objects.all().prefetch_related("stages")
    serializer_class = LotSerializer
    permission_classes = [IsAuthenticated & IsManagerOrReadOnly]
    filterset_fields = ("priority", "risk_state")
    search_fields = ("code",)
    ordering_fields = ("priority", "eta_date", "external_deadline")

    def get_queryset(self):
        qs = super().get_queryset()
        stage_key = self.request.query_params.get("stage_key")
        assignee = self.request.query_params.get("assignee")
        q = self.request.query_params.get("q")
        if stage_key:
            qs = qs.filter(stages__key=stage_key)
        if assignee:
            qs = qs.filter(stages__owner_id=assignee).distinct()
        if q:
            qs = qs.filter(code__icontains=q)
        return qs.distinct()

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated & IsManagerOrReadOnly])
    def split(self, request, pk=None):
        parent = self.get_object()
        data = request.data
        child = Lot.objects.create(
            code=data.get("code"),
            qty_plan=data.get("qty_plan", parent.qty_plan),
            external_deadline=data.get("external_deadline", parent.external_deadline),
            internal_deadline=data.get("internal_deadline", parent.internal_deadline),
            priority=data.get("priority", parent.priority),
            parent=parent,
        )
        log_event(request.user, "lot_split", child, {"parent": parent.id})
        serializer = self.get_serializer(child)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def events(self, request, pk=None):
        lot = self.get_object()
        events = EventLog.objects.filter(
            Q(entity_type="Lot", entity_id=str(lot.id)) | Q(metadata__lot=lot.id)
        ).order_by("-created_at")
        serializer = EventLogSerializer(events, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def stages(self, request, pk=None):
        lot = self.get_object()
        serializer = StageSerializer(lot.stages.all(), many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def timeline(self, request, pk=None):
        lot = self.get_object()
        entries = []
        for task in lot.tasks.all()[:50]:
            entries.append(
                {
                    "type": "task",
                    "id": task.id,
                    "title": task.title,
                    "body": task.description,
                    "created_at": task.created_at,
                    "meta": {"status": task.status, "is_blocker": task.is_blocker},
                }
            )
        for comment in lot.comments.all()[:50]:
            entries.append(
                {
                    "type": "comment",
                    "id": comment.id,
                    "title": "",
                    "body": comment.body,
                    "created_at": comment.created_at,
                    "meta": {"author": comment.author.username},
                }
            )
        for output in DailyOutput.objects.filter(stage__lot=lot)[:50]:
            entries.append(
                {
                    "type": "output",
                    "id": output.id,
                    "title": "Daily output",
                    "body": str(output.qty_good),
                    "created_at": output.created_at,
                    "meta": {"stage": output.stage.key, "date": output.date.isoformat()},
                }
            )
        entries = sorted(entries, key=lambda x: x["created_at"], reverse=True)
        serializer = TimelineEntrySerializer(entries, many=True)
        return Response(serializer.data)


class StageViewSet(viewsets.ModelViewSet):
    queryset = Stage.objects.select_related("lot", "owner")
    serializer_class = StageSerializer
    permission_classes = [IsAuthenticated & IsManagerOrReadOnly]
    http_method_names = ["get", "patch"]

    @action(detail=True, methods=["post", "get"], permission_classes=[IsAuthenticated])
    def daily(self, request, pk=None):
        stage = self.get_object()
        if request.method == "GET":
            start = request.query_params.get("from")
            end = request.query_params.get("to")
            qs = stage.daily_outputs.all()
            if start:
                qs = qs.filter(date__gte=start)
            if end:
                qs = qs.filter(date__lte=end)
            serializer = DailyOutputSerializer(qs, many=True)
            return Response(serializer.data)
        serializer = DailyOutputSerializer(data=request.data, context={"stage": stage, "request": request})
        serializer.is_valid(raise_exception=True)
        output = serializer.save()
        return Response(DailyOutputSerializer(output).data, status=status.HTTP_201_CREATED)


class DailyOutputViewSet(viewsets.ModelViewSet):
    queryset = DailyOutput.objects.select_related("stage", "stage__lot")
    serializer_class = DailyOutputSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["patch", "get"]

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def deviation(self, request, pk=None):
        output = self.get_object()
        serializer = DeviationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        deviation = serializer.save(daily_output=output, created_by=request.user)
        return Response(DeviationSerializer(deviation).data, status=status.HTTP_201_CREATED)


class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related("assignee", "lot", "stage")
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ("category", "lot")
    search_fields = ("title", "description")

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if params.get("mine") == "true":
            qs = qs.filter(assignee=self.request.user)
        if params.get("unassigned") == "true":
            qs = qs.filter(assignee__isnull=True)
        if params.get("blocker") == "true":
            qs = qs.filter(is_blocker=True)
        if params.get("overdue") == "true":
            qs = qs.filter(due_date__lt=timezone.now().date()).exclude(status="done")
        if params.get("lot_id"):
            qs = qs.filter(lot_id=params.get("lot_id"))
        return qs


class CommentViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = Comment.objects.select_related("author", "lot", "stage", "task")
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]


class DashboardViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        today = timezone.now().date()
        lots_red = Lot.objects.filter(risk_state="red").count()
        blocked = Stage.objects.filter(status="blocked").count()
        overdue_tasks = Task.objects.filter(is_blocker=True, status__in=["open", "in_progress"], due_date__lt=today).count()
        missing_daily = Stage.objects.filter(key="machining").exclude(daily_outputs__date=today).count()
        data = {
            "lots_red": lots_red,
            "blocked_stages": blocked,
            "overdue_blockers": overdue_tasks,
            "missing_daily_output": missing_daily,
        }
        return Response(data)

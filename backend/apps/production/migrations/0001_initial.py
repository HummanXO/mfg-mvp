from django.conf import settings
from django.db import migrations, models
import datetime
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Lot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('code', models.CharField(max_length=64, unique=True)),
                ('qty_plan', models.PositiveIntegerField()),
                ('external_deadline', models.DateField()),
                ('internal_deadline', models.DateField(blank=True, null=True)),
                (
                    'priority',
                    models.CharField(
                        choices=[('low', 'Low'), ('normal', 'Normal'), ('high', 'High')], default='normal', max_length=12
                    ),
                ),
                ('eta_date', models.DateField(blank=True, null=True)),
                (
                    'risk_state',
                    models.CharField(
                        choices=[('green', 'Green'), ('yellow', 'Yellow'), ('red', 'Red')], default='green', max_length=12
                    ),
                ),
                (
                    'parent',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='children',
                        to='production.lot',
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name='Stage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('key', models.CharField(max_length=32)),
                ('name', models.CharField(max_length=128)),
                ('order', models.PositiveIntegerField()),
                (
                    'status',
                    models.CharField(
                        choices=[
                            ('not_started', 'Not started'),
                            ('ready', 'Ready'),
                            ('in_progress', 'In progress'),
                            ('blocked', 'Blocked'),
                            ('done', 'Done'),
                            ('skipped', 'Skipped'),
                        ],
                        default='not_started',
                        max_length=16,
                    ),
                ),
                ('plan_duration_days', models.PositiveIntegerField(default=1)),
                ('setup_days', models.PositiveIntegerField(default=0)),
                ('rate_per_day', models.PositiveIntegerField(default=0)),
                (
                    'lot',
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='stages', to='production.lot'),
                ),
                (
                    'owner',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='owned_stages',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={'ordering': ['order']},
        ),
        migrations.CreateModel(
            name='Task',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('title', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                (
                    'status',
                    models.CharField(
                        choices=[('open', 'Open'), ('in_progress', 'In progress'), ('done', 'Done'), ('cancelled', 'Cancelled')],
                        default='open',
                        max_length=16,
                    ),
                ),
                ('is_blocker', models.BooleanField(default=False)),
                ('due_date', models.DateField(blank=True, null=True)),
                (
                    'category',
                    models.CharField(
                        choices=[
                            ('material', 'Material'),
                            ('tooling', 'Tooling'),
                            ('machine', 'Machine'),
                            ('quality', 'Quality'),
                            ('logistics', 'Logistics'),
                            ('facility', 'Facility'),
                            ('other', 'Other'),
                        ],
                        default='other',
                        max_length=32,
                    ),
                ),
                (
                    'assignee',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='tasks',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'created_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='created_tasks',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'lot',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='tasks',
                        to='production.lot',
                    ),
                ),
                (
                    'stage',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='tasks',
                        to='production.stage',
                    ),
                ),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='NotificationLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('fingerprint', models.CharField(max_length=128, unique=True)),
                ('chat_id', models.CharField(blank=True, max_length=64, null=True)),
                ('message', models.TextField()),
                (
                    'recipient',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='EventLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('action', models.CharField(max_length=128)),
                ('entity_type', models.CharField(max_length=64)),
                ('entity_id', models.CharField(max_length=64)),
                ('metadata', models.JSONField(default=dict)),
                (
                    'actor',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='DailyOutput',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('date', models.DateField(default=datetime.date.today)),
                ('qty_good', models.PositiveIntegerField(default=0)),
                ('qty_scrap', models.PositiveIntegerField(default=0)),
                (
                    'created_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='daily_outputs',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'stage',
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='daily_outputs', to='production.stage'),
                ),
            ],
            options={'ordering': ['-date']},
        ),
        migrations.CreateModel(
            name='Deviation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'reason_code',
                    models.CharField(
                        choices=[
                            ('machine', 'Machine'),
                            ('tooling', 'Tooling'),
                            ('material', 'Material'),
                            ('setup', 'Setup'),
                            ('personnel', 'Personnel'),
                            ('external', 'External'),
                            ('quality', 'Quality'),
                            ('other', 'Other'),
                        ],
                        max_length=32,
                    ),
                ),
                ('comment', models.TextField()),
                ('downtime_minutes', models.PositiveIntegerField(blank=True, null=True)),
                (
                    'created_by',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name='deviations',
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    'daily_output',
                    models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='deviation', to='production.dailyoutput'),
                ),
            ],
        ),
        migrations.CreateModel(
            name='Comment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('body', models.TextField()),
                (
                    'author',
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to=settings.AUTH_USER_MODEL),
                ),
                (
                    'lot',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='comments',
                        to='production.lot',
                    ),
                ),
                (
                    'stage',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='comments',
                        to='production.stage',
                    ),
                ),
                (
                    'task',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='comments',
                        to='production.task',
                    ),
                ),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.AddConstraint(
            model_name='dailyoutput',
            constraint=models.UniqueConstraint(fields=('stage', 'date'), name='unique_stage_date'),
        ),
        migrations.AddField(
            model_name='comment',
            name='mentions',
            field=models.ManyToManyField(blank=True, related_name='mentioned_in', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddConstraint(
            model_name='stage',
            constraint=models.UniqueConstraint(fields=('lot', 'key'), name='unique_lot_stage_key'),
        ),
    ]

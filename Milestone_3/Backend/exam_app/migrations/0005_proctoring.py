from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('exam_app', '0004_studentassignment_user_responses'),
    ]

    operations = [
        migrations.AddField(model_name='studentassignment', name='started_at',
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name='studentassignment', name='submitted_at',
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name='studentassignment', name='session_token',
                            field=models.CharField(blank=True, default='', max_length=64)),
        migrations.AddField(model_name='studentassignment', name='last_heartbeat',
                            field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name='studentassignment', name='flagged_questions',
                            field=models.JSONField(blank=True, default=list)),
        migrations.AddField(model_name='studentassignment', name='manual_marks',
                            field=models.JSONField(blank=True, default=dict)),
        migrations.AddField(model_name='studentassignment', name='objective_score',
                            field=models.FloatField(default=0.0)),
        migrations.AddField(model_name='studentassignment', name='is_finalised',
                            field=models.BooleanField(default=False)),
        migrations.AddField(model_name='studentassignment', name='suspicion_score',
                            field=models.IntegerField(default=0)),
        migrations.CreateModel(
            name='ProctorEvent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event_type', models.CharField(max_length=30)),
                ('detail', models.JSONField(blank=True, default=dict)),
                ('seconds_in', models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('assignment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,
                                                 related_name='proctor_events', to='exam_app.studentassignment')),
            ],
            options={'ordering': ['created_at', 'id']},
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('exam_app', '0005_proctoring'),
    ]

    operations = [
        migrations.AddField(model_name='teacher', name='phone',
                            field=models.CharField(blank=True, default='', max_length=20)),
        migrations.AddField(model_name='teacher', name='designation',
                            field=models.CharField(blank=True, default='', max_length=100)),
        migrations.AddField(model_name='teacher', name='bio',
                            field=models.TextField(blank=True, default='', max_length=600)),
    ]

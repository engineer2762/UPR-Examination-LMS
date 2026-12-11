from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('academics', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='college',
            name='academic_session',
            field=models.ForeignKey(
                blank=True,
                help_text='Academic session assigned to this college.',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='colleges',
                to='academics.academicsession',
            ),
        ),
    ]

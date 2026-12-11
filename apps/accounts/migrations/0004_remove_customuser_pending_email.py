from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0003_customuser_email_verification'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='customuser',
            name='pending_email',
        ),
    ]

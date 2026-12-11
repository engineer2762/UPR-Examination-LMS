# Generated for optional account profile photos.
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_customuser_department'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='profile_photo',
            field=models.FileField(blank=True, help_text='Optional profile photo (JPEG, PNG or WebP).', upload_to='profile_photos/%Y/%m/'),
        ),
    ]

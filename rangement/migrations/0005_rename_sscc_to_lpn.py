# Generated manually for renaming sscc to lpn

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('rangement', '0004_alter_rangement_reference_stock'),
    ]

    operations = [
        migrations.RenameField(
            model_name='rangement',
            old_name='sscc',
            new_name='lpn',
        ),
        migrations.RenameField(
            model_name='historicalrangement',
            old_name='sscc',
            new_name='lpn',
        ),
    ]


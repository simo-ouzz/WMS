# Generated manually for renaming sscc to lpn

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('mobile', '0004_alter_receptionmobile_statut_reception_pda_and_more'),
    ]

    operations = [
        migrations.RenameField(
            model_name='receptionpdamobile',
            old_name='sscc',
            new_name='lpn',
        ),
    ]


# Generated manually for adding LPN to Stock and MouvementStock

from django.db import migrations, models
import master.validators


class Migration(migrations.Migration):

    dependencies = [
        ('master', '0035_alter_mouvementstock_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='stock',
            name='lpn',
            field=models.CharField(
                blank=True,
                help_text="License Plate Number - Identifiant unique de l'unité logistique",
                max_length=40,
                null=True,
                validators=[master.validators.validate_lpn],
                verbose_name='LPN'
            ),
        ),
        migrations.AddField(
            model_name='mouvementstock',
            name='lpn',
            field=models.CharField(
                blank=True,
                help_text="License Plate Number - Identifiant unique de l'unité logistique",
                max_length=40,
                null=True,
                validators=[master.validators.validate_lpn],
                verbose_name='LPN'
            ),
        ),
        migrations.AddIndex(
            model_name='stock',
            index=models.Index(fields=['lpn'], name='master_stoc_lpn_idx'),
        ),
        migrations.AddIndex(
            model_name='stock',
            index=models.Index(fields=['reference_article', 'lpn'], name='master_stoc_ref_art_lpn_idx'),
        ),
        migrations.AddIndex(
            model_name='stock',
            index=models.Index(fields=['reference_emplacement', 'lpn'], name='master_stoc_ref_emp_lpn_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['lpn'], name='master_mouv_lpn_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['lpn', 'date'], name='master_mouv_lpn_date_idx'),
        ),
    ]


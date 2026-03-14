# Generated manually for TRANSFERT type support

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('master', '0031_mouvementstock_user'),
    ]

    operations = [
        migrations.AddField(
            model_name='mouvementstock',
            name='emplacement_source',
            field=models.CharField(blank=True, max_length=100, null=True, verbose_name='Emplacement source (pour TRANSFERT uniquement)'),
        ),
        migrations.AlterField(
            model_name='mouvementstock',
            name='type_mouvement',
            field=models.CharField(choices=[('ENTREE', 'Entrée'), ('SORTIE', 'Sortie'), ('TRANSFERT', 'Transfert')], max_length=10),
        ),
    ]


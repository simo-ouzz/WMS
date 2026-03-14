# Generated manually
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('master', '0040_alter_stock_unique_together'),
    ]

    operations = [
        migrations.AddField(
            model_name='parametrage',
            name='afficher_type_unite_logistique',
            field=models.BooleanField(
                default=False,
                help_text="Si coché, le champ 'Type d'unité logistique' sera visible lors de la génération de LPN. Par défaut, ce champ est masqué.",
                verbose_name="Afficher le type d'unité logistique (Palette/Carton/Colis/Conteneur)"
            ),
        ),
    ]


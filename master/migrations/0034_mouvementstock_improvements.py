# Generated manually for MouvementStock improvements

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('master', '0033_alter_mouvementstock_emplacement_source'),
        ('reception', '0001_initial'),
        ('commande', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='mouvementstock',
            name='categorie_mouvement',
            field=models.CharField(
                blank=True,
                choices=[('EXTERNE', 'Mouvement Externe'), ('INTERNE', 'Mouvement Interne')],
                help_text="Catégorie pour distinguer mouvements externes/internes",
                max_length=20,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='mouvementstock',
            name='reference_commande',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='commande.commande',
                verbose_name="Référence Commande (pour SORTIE)"
            ),
        ),
        migrations.AddField(
            model_name='mouvementstock',
            name='reference_reception',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='reception.reception',
                verbose_name="Référence Réception (pour ENTREE)"
            ),
        ),
        migrations.AddField(
            model_name='mouvementstock',
            name='reference_transfert',
            field=models.CharField(
                blank=True,
                max_length=50,
                null=True,
                verbose_name="Référence Transfert"
            ),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['type_mouvement', 'date'], name='master_mouv_type_mo_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['categorie_mouvement', 'date'], name='master_mouv_categor_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['article', 'date'], name='master_mouv_article_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['emplacement_code', 'date'], name='master_mouv_emplace_idx'),
        ),
        migrations.AddIndex(
            model_name='mouvementstock',
            index=models.Index(fields=['reference_article', 'date'], name='master_mouv_referen_idx'),
        ),
    ]


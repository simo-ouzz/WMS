from rest_framework import serializers
from pda.models import ReceptionPdaDetails

class ReceptionPdaDetailsSerializer(serializers.ModelSerializer):

    compte_reception = serializers.CharField(
        source='reception.compte_reception.name_compte', 
        read_only=True
    )
    nom_fournisseur = serializers.CharField(
        source='reception.nom_fournisseur.nom_fournisseur', 
        read_only=True
    )
    
    reference_emplacement = serializers.CharField(
        source='reference_emplacement.reference_emplacement', 
        read_only=True
    )
    reference_article  = serializers.CharField(
        source='reference_article.reference_article', 
        read_only=True
    )
    article_designation = serializers.CharField(
        source='reference_article.designation_article', 
        read_only=True
    )
    article_cod_bar1 = serializers.CharField(
        source='reference_article.cod_bar1', 
        read_only=True
    )
    famille = serializers.CharField(
        source='reference_article.famille_article', 
        read_only=True
    )

    class Meta:
        model = ReceptionPdaDetails
        fields = [
            'id',
            'compte_reception',
            'nom_fournisseur',
            'reception',
            'reference_article',
            'reference_emplacement',
            'article_designation',
            'article_cod_bar1',
            'famille',
            'quantite_ranger',
            'date_created_reception_pda',
        ]
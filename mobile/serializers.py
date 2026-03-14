from rest_framework import serializers
from .models import (
    TransfertMobile, ReceptionMobile, ReceptionPdaMobile, CommandeMobile, Detail_commandeMobile,
    ReceptionMobileReception, ReceptionPdaMobileReception, ReceptionTransactionMobile
)
from master.models import Article,Emplacement

from django.contrib.auth.models import User

class UserSerializer(serializers.ModelSerializer):
    idWmsUser = serializers.IntegerField(source='id', read_only=True)  # Ajouter un champ id_wms personnalisé

    class Meta:
        model = User
        fields = ['email', 'idWmsUser', 'nom', 'prenom', 'password']
        


class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = ['reference_article', 'famille_article__code_famille', 'designation_article', 'cod_bar1']

class EmplacementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Emplacement
        fields = ['reference_emplacement']



class ReceptionMobileSerializer(serializers.ModelSerializer):

    class Meta:
        model = ReceptionMobile
        fields = ['id', 'reference_reception', 'reference_reception_2', 'nom_fournisseur', 'compte_reception','statut_reception_pda']



class ReceptionPdaMobileSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField()
    reception = serializers.PrimaryKeyRelatedField(queryset=ReceptionPdaMobile.objects.all())
    statutRangementPda = serializers.CharField(source="statut_rangement_pda")
    quantiteRanger = serializers.IntegerField(source="quantite_ranger")
    dateStatutRanger = serializers.DateTimeField(source="date_statut_ranger", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutEnAttente = serializers.DateTimeField(source="date_statut_en_attente", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutEnCours = serializers.DateTimeField(source="date_statut_en_cours", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutCloturer = serializers.DateTimeField(source="date_statut_cloturer", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    referenceArticle = serializers.CharField(source="reference_article.reference_article")
    familleArticle = serializers.SerializerMethodField()
    designationArticle = serializers.SerializerMethodField()
    codBarreArticle = serializers.SerializerMethodField()
    referenceEmplacement = serializers.CharField(source="reference_emplacement.reference_emplacement", allow_null=True)
    suggestionEmplacement = serializers.CharField(source="suggeree_reference_emplacement.reference_emplacement", allow_null=True)
    userPda = serializers.PrimaryKeyRelatedField(source="user_pda", queryset=ReceptionPdaMobile.objects.all(), required=False, allow_null=True)
    createdAt = serializers.DateTimeField(source="date_created_reception_pda", format="%Y-%m-%dT%H:%M:%S")
    updatedAt = serializers.DateTimeField(source="date_updated_reception_pda", format="%Y-%m-%dT%H:%M:%S")
    nLot = serializers.CharField(source="n_lot", read_only=True)
    lpn = serializers.CharField(read_only=True)

    class Meta:
        model = ReceptionPdaMobile
        fields = [
            "id",
            "reception",
            "statutRangementPda",
            "quantiteRanger",
            "dateStatutRanger",
            "dateStatutEnAttente",
            "dateStatutEnCours",
            "dateStatutCloturer",
            "referenceArticle",
            "familleArticle",
            "designationArticle",
            "codBarreArticle",
            "referenceEmplacement",
            "suggestionEmplacement",
            "nLot",
            "userPda",
            "createdAt",
            "updatedAt",
            "lpn"
        ]
        
    def get_referenceArticle(self, obj):
        obj.reference_article.reference_article if obj.reference_article else None

    def get_familleArticle(self, obj):
        return obj.reference_article.famille_article.code_famille if obj.reference_article else None

    def get_designationArticle(self, obj):
        return obj.reference_article.designation_article if obj.reference_article else None

    def get_codBarreArticle(self, obj):
        return obj.reference_article.cod_bar1 if obj.reference_article else None
    
    def get_userPda(self, obj):
        return obj.userPda.nom + " "+obj.userPda.prenom  if obj.userPda else None



class CommandesMobileSerializer(serializers.ModelSerializer):
    referenceCommande = serializers.SerializerMethodField()
    statutCommande = serializers.SerializerMethodField()
    dateStatutEnAttente = serializers.DateTimeField(source='date_statut_en_attente', format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutEnCours = serializers.DateTimeField(source='date_statut_en_cours', format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutCloturer = serializers.DateTimeField(source='date_statut_cloturer', format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)

    class Meta:
        model = CommandeMobile
        fields = ['id', 'referenceCommande', 'statutCommande', 'client', 'dateStatutEnAttente', 'dateStatutEnCours', 'dateStatutCloturer']
    
    def get_referenceCommande(self, obj):
        """Récupère la référence de commande avec une valeur par défaut si None"""
        ref = getattr(obj, 'reference_commande', None)
        return ref if ref else ''
    
    def get_statutCommande(self, obj):
        """Récupère le statut avec une valeur par défaut si None"""
        statut = getattr(obj, 'statut_commande', None)
        return statut if statut else 'En attente'
    
        
        
        
        
        
class DetailCommandeSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField()
    commande = serializers.PrimaryKeyRelatedField(queryset=CommandeMobile.objects.all())
    statutDetailCommande = serializers.SerializerMethodField()
    quantiteAPreparer = serializers.IntegerField(source="quantite_a_preparer", allow_null=True, default=0)
    quantitePreparer = serializers.IntegerField(source="quantite_preparer", allow_null=True, default=0)
    dateStatutEnAttente = serializers.DateTimeField(source="date_statut_en_attente", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    # dateStatutEnCours supprimé : workflow direct (pas de statut "En cours" pour Detail_commandeMobile)
    dateStatutPreparer = serializers.DateTimeField(source="date_statut_preparer", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutCloturer = serializers.DateTimeField(source="date_statut_cloturer", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    referenceArticle = serializers.SerializerMethodField()
    referenceEmplacement = serializers.CharField(source="reference_emplacement.reference_emplacement", allow_null=True)
    familleArticle = serializers.SerializerMethodField()
    designationArticle = serializers.SerializerMethodField()
    userPda = serializers.PrimaryKeyRelatedField(source="user_pda", queryset=User.objects.all(), required=False, allow_null=True)
    codBarreArticle = serializers.SerializerMethodField()
    nLot = serializers.CharField(source="n_lot", required=False, allow_null=True)

    class Meta:
        model = Detail_commandeMobile
        fields = [
            "id",
            "commande",
            "statutDetailCommande",
            "quantiteAPreparer",
            "quantitePreparer",
            "dateStatutEnAttente",
            # "dateStatutEnCours" supprimé : workflow direct
            "dateStatutPreparer",
            "dateStatutCloturer",
            "referenceArticle",
            "familleArticle",
            "designationArticle",
            "referenceEmplacement",
            "userPda",
            "codBarreArticle",
            "nLot"
        ]

    def get_referenceArticle(self, obj):
        return obj.reference_article.reference_article if obj.reference_article else None
    
    def get_designationArticle(self, obj):
        return obj.reference_article.designation_article if obj.reference_article else None

    def get_codBarreArticle(self, obj):
        return obj.reference_article.cod_bar1 if obj.reference_article else None
    
    def get_familleArticle(self, obj):
        return obj.reference_article.famille_article.code_famille if obj.reference_article and obj.reference_article.famille_article else None
    
    def get_statutDetailCommande(self, obj):
        """Récupère le statut avec une valeur par défaut si None"""
        statut = getattr(obj, 'statut_detail_commande', None)
        return statut if statut else 'En attente'
    
    def to_representation(self, instance):
        """S'assurer que les valeurs None sont gérées correctement"""
        data = super().to_representation(instance)
        # Gérer les valeurs None pour les champs numériques
        if data.get('quantiteAPreparer') is None:
            quantite = getattr(instance, 'quantite_a_preparer', None)
            data['quantiteAPreparer'] = quantite if quantite is not None else 0
        if data.get('quantitePreparer') is None:
            quantite = getattr(instance, 'quantite_preparer', None)
            data['quantitePreparer'] = quantite if quantite is not None else 0
        return data



class TransfertMobileSerializer(serializers.ModelSerializer):

    id = serializers.IntegerField()
    referenceArticle = serializers.CharField(source="reference_article.reference_article")
    statut = serializers.CharField(source="statut_transfert")
    familleArticle = serializers.SerializerMethodField()
    designationArticle = serializers.SerializerMethodField()
    quantiteTransferer = serializers.CharField(source="quantite_transferer")
    codBarreArticle = serializers.SerializerMethodField()
    emplacemtArticle = serializers.SerializerMethodField()

    
    class Meta:
        model = TransfertMobile
        fields = [
            "id",
            "referenceArticle",
            "familleArticle",
            "designationArticle",
            "quantiteTransferer",
            "codBarreArticle",
            "emplacemtArticle",
            "statut"
        ]
        
    def get_referenceArticle(self, obj):
        obj.reference_article.reference_article if obj.reference_article else None
    def get_designationArticle(self, obj):
        return obj.reference_article.designation_article if obj.reference_article else None

    def get_codBarreArticle(self, obj):
        return obj.reference_article.cod_bar1 if obj.reference_article else None
    def get_familleArticle(self, obj):
        return obj.reference_article.famille_article.code_famille if obj.reference_article else None
    def get_emplacemtArticle(self, obj):
        return obj.ancien_reference_emplacement.reference_emplacement if obj.ancien_reference_emplacement else None


# ==================== SERIALIZERS RÉCEPTION MOBILE (SÉPARÉS DU RANGEMENT) ====================

class ReceptionMobileReceptionSerializer(serializers.ModelSerializer):
    """Serializer pour ReceptionMobileReception (entête réception mobile)"""
    
    statutReceptionMobile = serializers.CharField(source='statut_reception_mobile')
    dateStatutEnCours = serializers.DateTimeField(
        source='date_statut_en_cours',
        format="%Y-%m-%dT%H:%M:%S",
        required=False,
        allow_null=True
    )
    dateCreated = serializers.DateTimeField(
        source='date_created',
        format="%Y-%m-%dT%H:%M:%S"
    )
    
    class Meta:
        model = ReceptionMobileReception
        fields = [
            'id',
            'reference_reception',
            'reference_reception_2',
            'compte_reception',
            'nom_fournisseur',
            'statutReceptionMobile',
            'dateStatutEnCours',
            'dateCreated'
        ]


class ReceptionPdaMobileReceptionSerializer(serializers.ModelSerializer):
    """Serializer pour ReceptionPdaMobileReception (lignes réception mobile)"""
    
    reception = serializers.PrimaryKeyRelatedField(source='reception_mobile', read_only=True)
    referenceArticle = serializers.SerializerMethodField()
    quantitePrevue = serializers.IntegerField(source='quantite_prevue')
    quantiteRecue = serializers.IntegerField(source='quantite_recue')
    quantiteConforme = serializers.IntegerField(source='quantite_conforme')
    quantiteNonConforme = serializers.IntegerField(source='quantite_non_conforme')
    statutReceptionMobile = serializers.CharField(source='statut_reception_mobile')
    statutArticle = serializers.CharField(source='statut_article')
    nLot = serializers.CharField(source='n_lot', allow_null=True)
    nLotRequis = serializers.BooleanField(source='n_lot_requis')
    nLotVerifie = serializers.BooleanField(source='n_lot_verifie')
    
    class Meta:
        model = ReceptionPdaMobileReception
        fields = [
            'id',
            'reception',
            'referenceArticle',
            'quantitePrevue',
            'quantiteRecue',
            'quantiteConforme',
            'quantiteNonConforme',
            'statutReceptionMobile',
            'statutArticle',
            'nLot',
            'nLotRequis',
            'nLotVerifie'
        ]
    
    def get_referenceArticle(self, obj):
        """Retourne les informations de l'article"""
        if obj.reference_article:
            return {
                'id': obj.reference_article.id,
                'reference_article': obj.reference_article.reference_article,
                'designation': obj.reference_article.designation_article,
                'cod_barre': obj.reference_article.cod_bar1 if hasattr(obj.reference_article, 'cod_bar1') else None
            }
        return None


class ReceptionTransactionMobileSerializer(serializers.ModelSerializer):
    """Serializer pour ReceptionTransactionMobile (transactions réception)"""
    
    quantite = serializers.IntegerField()
    statutQualite = serializers.CharField(source='statut_qualite')
    statutArticle = serializers.CharField(source='statut_article')
    nLot = serializers.CharField(source='n_lot', allow_null=True)
    userPda = serializers.SerializerMethodField()
    dateTransaction = serializers.DateTimeField(
        source='date_transaction',
        format="%Y-%m-%dT%H:%M:%S"
    )
    
    class Meta:
        model = ReceptionTransactionMobile
        fields = [
            'id',
            'quantite',
            'statutQualite',
            'statutArticle',
            'nLot',
            'userPda',
            'dateTransaction',
            'observation'
        ]
    
    def get_userPda(self, obj):
        """Retourne les informations de l'utilisateur PDA"""
        if obj.user_pda:
            return {
                'id': obj.user_pda.id,
                'username': obj.user_pda.username
            }
        return None


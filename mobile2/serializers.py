from rest_framework import serializers
from .models import TransfertMobile,ReceptionMobile, ReceptionPdaMobile,CommandeMobile,Detail_commandeMobile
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
    sscc = serializers.CharField(read_only=True)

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
            "sscc"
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
    # details = ReceptionDetailSerializer(many=True)

    class Meta:
        model = CommandeMobile
        fields = ['id', 'reference_commande', 'statut_commande', 'client', 'date_statut_en_attente', 'date_statut_en_cours','date_statut_cloturer']
        
        
        
        
        
class DetailCommandeSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField()
    commande = serializers.PrimaryKeyRelatedField(queryset=CommandeMobile.objects.all())
    statut_detail_commande = serializers.CharField()
    quantite_a_preparer = serializers.IntegerField()
    quantite_preparer = serializers.IntegerField()
    dateStatutEnAttente = serializers.DateTimeField(source="date_statut_en_attente", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutEnCours = serializers.DateTimeField(source="date_statut_en_cours", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    dateStatutCloturer = serializers.DateTimeField(source="date_statut_cloturer", format="%Y-%m-%dT%H:%M:%S", required=False, allow_null=True)
    referenceArticle = serializers.CharField(source="reference_article.reference_article")
    referenceEmplacement = serializers.CharField(source="reference_emplacement.reference_emplacement")
    familleArticle = serializers.SerializerMethodField()
    designationArticle = serializers.SerializerMethodField()
    userPda = serializers.PrimaryKeyRelatedField(source="user_pda", queryset=ReceptionPdaMobile.objects.all(), required=False, allow_null=True)
    codBarreArticle = serializers.SerializerMethodField()

    class Meta:
        model = ReceptionPdaMobile
        fields = [
            "id",
            "commande",
            "statut_detail_commande",
            "quantite_a_preparer",
            "quantite_preparer",
            "dateStatutEnAttente",
            "dateStatutEnCours",
            "dateStatutCloturer",
            "referenceArticle",
            "familleArticle",
            "designationArticle",
            "referenceEmplacement",
            "userPda",
            "codBarreArticle",
        ]

    def get_referenceArticle(self, obj):
        obj.reference_article.reference_article if obj.reference_article else None
    def get_designationArticle(self, obj):
        return obj.reference_article.designation_article if obj.reference_article else None

    def get_codBarreArticle(self, obj):
        return obj.reference_article.cod_bar1 if obj.reference_article else None
    
    def get_userPda(self, obj):
        return obj.userPda.nom + " "+obj.userPda.prenom  if obj.userPda else None
    
    def get_familleArticle(self, obj):
        return obj.reference_article.famille_article.code_famille if obj.reference_article else None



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


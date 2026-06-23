from rest_framework import serializers
from .models import DimCompany, DimYear, FactProfitLoss, FactBalanceSheet, FactCashFlow, FactMlScores, FactAnalysis

class DimCompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = DimCompany
        fields = '__all__'

class DimYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = DimYear
        fields = '__all__'

class FactProfitLossSerializer(serializers.ModelSerializer):
    year_label = serializers.CharField(source='year.year_label', read_only=True)
    fiscal_year = serializers.IntegerField(source='year.fiscal_year', read_only=True)
    is_ttm = serializers.BooleanField(source='year.is_ttm', read_only=True)

    class Meta:
        model = FactProfitLoss
        fields = '__all__'

class FactBalanceSheetSerializer(serializers.ModelSerializer):
    year_label = serializers.CharField(source='year.year_label', read_only=True)
    fiscal_year = serializers.IntegerField(source='year.fiscal_year', read_only=True)

    class Meta:
        model = FactBalanceSheet
        fields = '__all__'

class FactCashFlowSerializer(serializers.ModelSerializer):
    year_label = serializers.CharField(source='year.year_label', read_only=True)
    fiscal_year = serializers.IntegerField(source='year.fiscal_year', read_only=True)

    class Meta:
        model = FactCashFlow
        fields = '__all__'

class FactMlScoresSerializer(serializers.ModelSerializer):
    class Meta:
        model = FactMlScores
        fields = '__all__'

class FactAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = FactAnalysis
        fields = '__all__'

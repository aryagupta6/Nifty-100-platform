from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from .models import DimCompany, DimYear, FactProfitLoss, FactBalanceSheet, FactCashFlow, FactMlScores, FactAnalysis
from .serializers import (
    DimCompanySerializer, FactProfitLossSerializer, FactBalanceSheetSerializer, 
    FactCashFlowSerializer, FactMlScoresSerializer
)

class CompanyListAPIView(APIView):
    """
    GET /api/partner/v1/companies/
    Returns a list of all Nifty 100 tickers and their company profiles.
    Supports basic sector filtering.
    """
    def get(self, request):
        sector = request.query_params.get('sector', None)
        queryset = DimCompany.objects.all()
        if sector:
            queryset = queryset.filter(sector__iexact=sector)
            
        serializer = DimCompanySerializer(queryset, many=True)
        return Response(serializer.data)


class CompanyFullFinancialsAPIView(APIView):
    """
    GET /api/partner/v1/companies/{symbol}/full/
    Returns the complete profile, P&L, Balance Sheet, Cash Flow, and ML scores history for a company.
    """
    def get(self, request, symbol):
        symbol_upper = symbol.upper()
        try:
            company = DimCompany.objects.get(symbol=symbol_upper)
        except DimCompany.DoesNotExist:
            return Response(
                {"error": f"Company with symbol '{symbol_upper}' not found."},
                status=status.HTTP_404_NOT_FOUND
            )
            
        # Retrieve facts, ordering by year sort_order
        fact_pl = FactProfitLoss.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
        fact_bs = FactBalanceSheet.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
        fact_cf = FactCashFlow.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
        
        # Get historical ML scores, ordering by date
        ml_scores = FactMlScores.objects.filter(symbol=symbol_upper).order_by('computed_at')
        
        return Response({
            "company": DimCompanySerializer(company).data,
            "profit_loss": FactProfitLossSerializer(fact_pl, many=True).data,
            "balance_sheet": FactBalanceSheetSerializer(fact_bs, many=True).data,
            "cash_flow": FactCashFlowSerializer(fact_cf, many=True).data,
            "ml_scores": FactMlScoresSerializer(ml_scores, many=True).data
        })


class ScreenerAPIView(APIView):
    """
    GET /api/partner/v1/screener/
    Allows channel partners to filter and screen companies by sector and financial criteria.
    Criteria is applied against the latest standard annual fiscal year (March 2024 / year_id=40).
    """
    def get(self, request):
        # 1. Resolve latest standard March fiscal year
        try:
            latest_year = DimYear.objects.filter(
                year_label__startswith='Mar', is_ttm=False, is_half_year=False
            ).order_by('-sort_order').first()
            
            latest_year_id = latest_year.year_id if latest_year else 40
        except Exception:
            latest_year_id = 40
            
        # Get request parameters
        sector = request.query_params.get('sector', None)
        min_sales = request.query_params.get('min_sales', None)
        max_sales = request.query_params.get('max_sales', None)
        min_de = request.query_params.get('min_debt_to_equity', None)
        max_de = request.query_params.get('max_debt_to_equity', None)
        min_score = request.query_params.get('min_overall_score', None)
        max_score = request.query_params.get('max_overall_score', None)
        
        # Base company query
        company_query = DimCompany.objects.all()
        if sector:
            company_query = company_query.filter(sector__iexact=sector)
            
        # Get latest ML scores run for score filter
        latest_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
        
        # Build lists of symbols satisfying each financial constraint
        filtered_symbols = None
        
        # Apply Sales Filters (FactProfitLoss)
        if min_sales or max_sales:
            pl_filters = Q(year_id=latest_year_id)
            if min_sales:
                pl_filters &= Q(sales__gte=float(min_sales))
            if max_sales:
                pl_filters &= Q(sales__lte=float(max_sales))
                
            pl_symbols = set(FactProfitLoss.objects.filter(pl_filters).values_list('symbol', flat=True))
            filtered_symbols = pl_symbols if filtered_symbols is None else filtered_symbols.intersection(pl_symbols)
            
        # Apply Debt to Equity Filters (FactBalanceSheet)
        if min_de or max_de:
            bs_filters = Q(year_id=latest_year_id)
            if min_de:
                bs_filters &= Q(debt_to_equity__gte=float(min_de))
            if max_de:
                bs_filters &= Q(debt_to_equity__lte=float(max_de))
                
            bs_symbols = set(FactBalanceSheet.objects.filter(bs_filters).values_list('symbol', flat=True))
            filtered_symbols = bs_symbols if filtered_symbols is None else filtered_symbols.intersection(bs_symbols)
            
        # Apply Health Score Filters (FactMlScores)
        if min_score or max_score:
            score_symbols = set()
            for score in latest_scores:
                val = float(score.overall_score)
                satisfied = True
                if min_score and val < float(min_score):
                    satisfied = False
                if max_score and val > float(max_score):
                    satisfied = False
                if satisfied:
                    # In DB, the symbol column maps to a ForeignKey object, but values_list/raw extracts string
                    score_symbols.add(score.symbol_id)
            filtered_symbols = score_symbols if filtered_symbols is None else filtered_symbols.intersection(score_symbols)
            
        # Apply symbol intersections to base query
        if filtered_symbols is not None:
            company_query = company_query.filter(symbol__in=list(filtered_symbols))
            
        serializer = DimCompanySerializer(company_query, many=True)
        return Response(serializer.data)


class LatestMLScoresAPIView(APIView):
    """
    GET /api/partner/v1/scores/
    Returns the latest computed ML health scores for all Nifty 100 companies.
    """
    def get(self, request):
        # Query latest record per symbol using PostgreSQL DISTINCT ON symbol
        latest_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
        serializer = FactMlScoresSerializer(latest_scores, many=True)
        
        # Enhance response with company names
        companies_map = {c.symbol: c.company_name for c in DimCompany.objects.all()}
        response_data = []
        for item in serializer.data:
            symbol = item.get('symbol')
            # If symbol is dictionary or foreign key ID (due to serialization of FK)
            if isinstance(symbol, dict):
                sym_str = symbol.get('symbol')
            else:
                sym_str = str(symbol)
            
            item['company_name'] = companies_map.get(sym_str, "Unknown")
            response_data.append(item)
            
        return Response(response_data)

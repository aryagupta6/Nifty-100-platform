import json
from django.shortcuts import render, get_object_or_404
from django.http import Http404
from django.db.models import Q
from companies.models import DimCompany, DimYear, FactProfitLoss, FactBalanceSheet, FactCashFlow, FactMlScores, FactProsCons

def get_latest_standard_year():
    """Helper to get the latest standard March fiscal year ID."""
    try:
        latest_year = DimYear.objects.filter(
            year_label__startswith='Mar', is_ttm=False, is_half_year=False
        ).order_by('-sort_order').first()
        return latest_year.year_id if latest_year else 40
    except Exception:
        return 40

def home_view(request):
    """
    Renders the public homepage displaying aggregate market statistics,
    top/bottom performing companies by health, and search functionality.
    """
    latest_yr_id = get_latest_standard_year()
    
    # 1. Search Query
    search_query = request.GET.get('q', '').strip()
    search_results = []
    if search_query:
        search_results = DimCompany.objects.filter(
            Q(symbol__icontains=search_query) | Q(company_name__icontains=search_query)
        )[:10]
        
    # 2. General Stats
    total_companies = DimCompany.objects.count()
    sectors = DimCompany.objects.values_list('sector', flat=True).distinct()
    total_sectors = len(sectors)
    
    # 3. Get latest ML Scores for all companies
    # DISTINCT ON symbol ordered by computed_at DESC
    latest_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
    
    # Create maps for score retrieval
    scores_map = {s.symbol_id: s for s in latest_scores}
    
    # Get top 5 and bottom 5 by score
    sorted_scores = sorted(latest_scores, key=lambda x: x.overall_score, reverse=True)
    top_health = []
    for s in sorted_scores[:6]:
        try:
            comp = DimCompany.objects.get(symbol=s.symbol_id)
            top_health.append({
                'symbol': comp.symbol,
                'company_name': comp.company_name,
                'sector': comp.sector,
                'score': float(s.overall_score),
                'label': s.health_label
            })
        except DimCompany.DoesNotExist:
            continue
            
    bottom_health = []
    for s in reversed(sorted_scores[-6:]):
        try:
            comp = DimCompany.objects.get(symbol=s.symbol_id)
            bottom_health.append({
                'symbol': comp.symbol,
                'company_name': comp.company_name,
                'sector': comp.sector,
                'score': float(s.overall_score),
                'label': s.health_label
            })
        except DimCompany.DoesNotExist:
            continue

    # 4. Get Top 5 by Sales in latest year
    top_sales_pl = FactProfitLoss.objects.filter(year_id=latest_yr_id).order_by('-sales')[:6]
    top_sales = []
    for pl in top_sales_pl:
        try:
            comp = DimCompany.objects.get(symbol=pl.symbol_id)
            score_obj = scores_map.get(comp.symbol)
            top_sales.append({
                'symbol': comp.symbol,
                'company_name': comp.company_name,
                'sales': float(pl.sales),
                'score': float(score_obj.overall_score) if score_obj else 0.0,
                'label': score_obj.health_label if score_obj else 'N/A'
            })
        except DimCompany.DoesNotExist:
            continue

    context = {
        'total_companies': total_companies,
        'total_sectors': total_sectors,
        'top_health': top_health[:5],
        'bottom_health': bottom_health[:5],
        'top_sales': top_sales[:5],
        'search_query': search_query,
        'search_results': search_results,
    }
    return render(request, 'dashboard/home.html', context)


def screener_view(request):
    """
    Interactive screener page allowing users to filter the 100 companies.
    """
    latest_yr_id = get_latest_standard_year()
    
    # Filters
    sector = request.GET.get('sector', '')
    min_sales = request.GET.get('min_sales', '')
    max_sales = request.GET.get('max_sales', '')
    min_score = request.GET.get('min_score', '')
    max_score = request.GET.get('max_score', '')
    min_de = request.GET.get('min_debt_to_equity', '')
    max_de = request.GET.get('max_debt_to_equity', '')
    
    sectors = DimCompany.objects.values_list('sector', flat=True).distinct().order_by('sector')
    
    company_query = DimCompany.objects.all()
    if sector:
        company_query = company_query.filter(sector=sector)
        
    latest_scores = FactMlScores.objects.order_by('symbol', '-computed_at').distinct('symbol')
    scores_map = {s.symbol_id: s for s in latest_scores}
    
    # Intersections
    filtered_symbols = None
    
    if min_sales or max_sales:
        pl_filters = Q(year_id=latest_yr_id)
        if min_sales:
            pl_filters &= Q(sales__gte=float(min_sales))
        if max_sales:
            pl_filters &= Q(sales__lte=float(max_sales))
        pl_symbols = set(FactProfitLoss.objects.filter(pl_filters).values_list('symbol', flat=True))
        filtered_symbols = pl_symbols if filtered_symbols is None else filtered_symbols.intersection(pl_symbols)
        
    if min_de or max_de:
        bs_filters = Q(year_id=latest_yr_id)
        if min_de:
            bs_filters &= Q(debt_to_equity__gte=float(min_de))
        if max_de:
            bs_filters &= Q(debt_to_equity__lte=float(max_de))
        bs_symbols = set(FactBalanceSheet.objects.filter(bs_filters).values_list('symbol', flat=True))
        filtered_symbols = bs_symbols if filtered_symbols is None else filtered_symbols.intersection(bs_symbols)
        
    if min_score or max_score:
        score_symbols = set()
        for s in latest_scores:
            val = float(s.overall_score)
            satisfied = True
            if min_score and val < float(min_score):
                satisfied = False
            if max_score and val > float(max_score):
                satisfied = False
            if satisfied:
                score_symbols.add(s.symbol_id)
        filtered_symbols = score_symbols if filtered_symbols is None else filtered_symbols.intersection(score_symbols)
        
    if filtered_symbols is not None:
        company_query = company_query.filter(symbol__in=list(filtered_symbols))
        
    # Assemble screener results table
    results = []
    for comp in company_query:
        score_obj = scores_map.get(comp.symbol)
        
        # Fetch latest metrics
        pl_obj = FactProfitLoss.objects.filter(symbol=comp.symbol, year_id=latest_yr_id).first()
        bs_obj = FactBalanceSheet.objects.filter(symbol=comp.symbol, year_id=latest_yr_id).first()
        
        results.append({
            'symbol': comp.symbol,
            'company_name': comp.company_name,
            'sector': comp.sector,
            'sales': float(pl_obj.sales) if pl_obj and pl_obj.sales is not None else 0.0,
            'opm': float(pl_obj.opm_pct) * 100 if pl_obj and pl_obj.opm_pct is not None else 0.0,
            'debt_to_equity': float(bs_obj.debt_to_equity) if bs_obj and bs_obj.debt_to_equity is not None else 0.0,
            'score': float(score_obj.overall_score) if score_obj else 0.0,
            'label': score_obj.health_label if score_obj else 'N/A',
        })
        
    # Sort results by overall score descending
    results = sorted(results, key=lambda x: x['score'], reverse=True)
    
    context = {
        'sectors': sectors,
        'results': results,
        # Maintain filter state in form
        'selected_sector': sector,
        'min_sales': min_sales,
        'max_sales': max_sales,
        'min_score': min_score,
        'max_score': max_score,
        'min_debt_to_equity': min_de,
        'max_debt_to_equity': max_de,
    }
    return render(request, 'dashboard/screener.html', context)


def compare_view(request):
    """
    Renders side-by-side company comparison.
    """
    latest_yr_id = get_latest_standard_year()
    companies = DimCompany.objects.all().order_by('symbol')
    
    symbol1 = request.GET.get('c1', '').strip().upper()
    symbol2 = request.GET.get('c2', '').strip().upper()
    
    comp1_data = None
    comp2_data = None
    
    if symbol1 and symbol2:
        try:
            c1 = DimCompany.objects.get(symbol=symbol1)
            c2 = DimCompany.objects.get(symbol=symbol2)
            
            # Fetch latest data for c1
            pl1 = FactProfitLoss.objects.filter(symbol=symbol1, year_id=latest_yr_id).first()
            bs1 = FactBalanceSheet.objects.filter(symbol=symbol1, year_id=latest_yr_id).first()
            cf1 = FactCashFlow.objects.filter(symbol=symbol1, year_id=latest_yr_id).first()
            score1 = FactMlScores.objects.filter(symbol=symbol1).order_by('-computed_at').first()
            
            # Fetch latest data for c2
            pl2 = FactProfitLoss.objects.filter(symbol=symbol2, year_id=latest_yr_id).first()
            bs2 = FactBalanceSheet.objects.filter(symbol=symbol2, year_id=latest_yr_id).first()
            cf2 = FactCashFlow.objects.filter(symbol=symbol2, year_id=latest_yr_id).first()
            score2 = FactMlScores.objects.filter(symbol=symbol2).order_by('-computed_at').first()
            
            comp1_data = {
                'profile': c1,
                'sales': float(pl1.sales) if pl1 and pl1.sales is not None else 0.0,
                'opm': float(pl1.opm_pct) * 100 if pl1 and pl1.opm_pct is not None else 0.0,
                'net_profit': float(pl1.net_profit) if pl1 and pl1.net_profit is not None else 0.0,
                'debt_to_equity': float(bs1.debt_to_equity) if bs1 and bs1.debt_to_equity is not None else 0.0,
                'ccr': float(cf1.cash_conversion_ratio) if cf1 and cf1.cash_conversion_ratio is not None else 0.0,
                'score': float(score1.overall_score) if score1 else 0.0,
                'label': score1.health_label if score1 else 'N/A',
                'leverage_score': float(score1.leverage_score) if score1 else 0.0,
                'profitability_score': float(score1.profitability_score) if score1 else 0.0,
                'growth_score': float(score1.growth_score) if score1 else 0.0,
            }
            
            comp2_data = {
                'profile': c2,
                'sales': float(pl2.sales) if pl2 and pl2.sales is not None else 0.0,
                'opm': float(pl2.opm_pct) * 100 if pl2 and pl2.opm_pct is not None else 0.0,
                'net_profit': float(pl2.net_profit) if pl2 and pl2.net_profit is not None else 0.0,
                'debt_to_equity': float(bs2.debt_to_equity) if bs2 and bs2.debt_to_equity is not None else 0.0,
                'ccr': float(cf2.cash_conversion_ratio) if cf2 and cf2.cash_conversion_ratio is not None else 0.0,
                'score': float(score2.overall_score) if score2 else 0.0,
                'label': score2.health_label if score2 else 'N/A',
                'leverage_score': float(score2.leverage_score) if score2 else 0.0,
                'profitability_score': float(score2.profitability_score) if score2 else 0.0,
                'growth_score': float(score2.growth_score) if score2 else 0.0,
            }
        except (DimCompany.DoesNotExist, Exception) as e:
            pass
            
    context = {
        'companies': companies,
        'c1': symbol1,
        'c2': symbol2,
        'comp1': comp1_data,
        'comp2': comp2_data,
    }
    return render(request, 'dashboard/compare.html', context)


def company_detail_view(request, symbol):
    """
    Renders detailed interactive dashboard for a single company.
    """
    symbol_upper = symbol.strip().upper()
    company = get_object_or_404(DimCompany, symbol=symbol_upper)
    
    # 1. Fetch historical tables sorted by sort_order
    pl_history = FactProfitLoss.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
    bs_history = FactBalanceSheet.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
    cf_history = FactCashFlow.objects.filter(symbol=symbol_upper).select_related('year').order_by('year__sort_order')
    
    # 2. Fetch ML scores
    scores_history = FactMlScores.objects.filter(symbol=symbol_upper).order_by('-computed_at')
    latest_score = scores_history.first()
    
    # 3. Pros and Cons list
    pros_cons = FactProsCons.objects.filter(symbol=symbol_upper).order_by('is_pro', '-confidence')
    pros = [item.text for item in pros_cons if item.is_pro]
    cons = [item.text for item in pros_cons if not item.is_pro]
    
    # 4. Format chart data (filter out TTM for historical line graphs to avoid jumps)
    chart_years = []
    chart_sales = []
    chart_profit = []
    chart_de = []
    chart_fcf = []
    
    # Link balance sheet and cash flow by year for plotting
    bs_map = {b.year_id: b for b in bs_history}
    cf_map = {c.year_id: c for c in cf_history}
    
    for pl in pl_history:
        # Exclude TTM or half-years from long-term trend line charts
        if pl.year.is_ttm or pl.year.is_half_year:
            continue
        chart_years.append(pl.year.year_label)
        chart_sales.append(float(pl.sales) if pl.sales is not None else 0.0)
        chart_profit.append(float(pl.net_profit) if pl.net_profit is not None else 0.0)
        
        bs = bs_map.get(pl.year_id)
        chart_de.append(float(bs.debt_to_equity) if bs and bs.debt_to_equity is not None else 0.0)
        
        cf = cf_map.get(pl.year_id)
        chart_fcf.append(float(cf.free_cash_flow) if cf and cf.free_cash_flow is not None else 0.0)
        
    context = {
        'company': company,
        'pl_history': pl_history,
        'bs_history': bs_history,
        'cf_history': cf_history,
        'latest_score': latest_score,
        'pros': pros,
        'cons': cons,
        'chart_years': json.dumps(chart_years),
        'chart_sales': json.dumps(chart_sales),
        'chart_profit': json.dumps(chart_profit),
        'chart_de': json.dumps(chart_de),
        'chart_fcf': json.dumps(chart_fcf),
    }
    return render(request, 'dashboard/detail.html', context)

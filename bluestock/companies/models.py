from django.db import models

class DimCompany(models.Model):
    symbol = models.CharField(primary_key=True, max_length=20)
    company_name = models.CharField(max_length=255)
    sector = models.CharField(max_length=100)
    sub_sector = models.CharField(max_length=100, blank=True, null=True)
    company_logo = models.TextField(blank=True, null=True)
    website = models.TextField(blank=True, null=True)
    nse_url = models.TextField(blank=True, null=True)
    bse_url = models.TextField(blank=True, null=True)
    face_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    book_value = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    about_company = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dim_company'

    def __str__(self):
        return f"{self.symbol} - {self.company_name}"


class DimHealthLabel(models.Model):
    label_id = models.IntegerField(primary_key=True)
    label_name = models.CharField(unique=True, max_length=50)
    min_score = models.IntegerField()
    max_score = models.IntegerField()
    color_hex = models.CharField(max_length=10)

    class Meta:
        managed = False
        db_table = 'dim_health_label'


class DimSector(models.Model):
    sector_id = models.IntegerField(primary_key=True)
    sector_name = models.CharField(unique=True, max_length=100)
    sector_code = models.CharField(unique=True, max_length=100)
    description = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'dim_sector'


class DimYear(models.Model):
    year_id = models.IntegerField(primary_key=True)
    year_label = models.CharField(unique=True, max_length=50)
    fiscal_year = models.IntegerField()
    quarter = models.CharField(max_length=10)
    is_ttm = models.BooleanField(blank=True, null=True)
    is_half_year = models.BooleanField(blank=True, null=True)
    sort_order = models.IntegerField()

    class Meta:
        managed = False
        db_table = 'dim_year'

    def __str__(self):
        return self.year_label


class FactAnalysis(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    period_label = models.CharField(max_length=10)
    compounded_sales_growth_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    compounded_profit_growth_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    stock_price_cagr_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    roe_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_analysis'
        unique_together = (('symbol', 'period_label'),)


class FactBalanceSheet(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    year = models.ForeignKey(DimYear, models.DO_NOTHING)
    equity_capital = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    reserves = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    borrowings = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    other_liabilities = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    total_liabilities = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    fixed_assets = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    cwip = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    investments = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    other_assets = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    total_assets = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    debt_to_equity = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    equity_ratio = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    book_value_per_share = models.DecimalField(max_digits=18, decimal_places=4, blank=True, null=True)
    asset_turnover = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    return_on_assets = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_balance_sheet'
        unique_together = (('symbol', 'year'),)


class FactCashFlow(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    year = models.ForeignKey(DimYear, models.DO_NOTHING)
    operating_activity = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    investing_activity = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    financing_activity = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    net_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    free_cash_flow = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    cash_conversion_ratio = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_cash_flow'
        unique_together = (('symbol', 'year'),)


class FactDocuments(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    fiscal_year = models.IntegerField()
    year = models.ForeignKey(DimYear, models.DO_NOTHING, blank=True, null=True)
    annual_report_url = models.TextField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_documents'
        unique_together = (('symbol', 'fiscal_year'),)


class FactMlScores(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    computed_at = models.DateTimeField()
    overall_score = models.DecimalField(max_digits=15, decimal_places=2)
    profitability_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    growth_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    leverage_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    cashflow_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    dividend_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    trend_score = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    health_label = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_ml_scores'
        unique_together = (('symbol', 'computed_at'),)


class FactProfitLoss(models.Model):
    symbol = models.OneToOneField(DimCompany, models.DO_NOTHING, db_column='symbol', primary_key=True, related_name='+')
    year = models.ForeignKey(DimYear, models.DO_NOTHING)
    sales = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    expenses = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    operating_profit = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    opm_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    other_income = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    interest = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    depreciation = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    profit_before_tax = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    tax_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    net_profit = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    eps = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    dividend_payout_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    net_profit_margin_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    expense_ratio_pct = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)
    interest_coverage = models.DecimalField(max_digits=15, decimal_places=4, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_profit_loss'
        unique_together = (('symbol', 'year'),)

    @property
    def opm_pct_display(self):
        return float(self.opm_pct) * 100 if self.opm_pct is not None else 0.0


class FactProsCons(models.Model):
    symbol = models.ForeignKey(DimCompany, models.DO_NOTHING, db_column='symbol', blank=True, null=True)
    is_pro = models.BooleanField()
    category = models.CharField(max_length=100)
    text = models.TextField()
    source = models.CharField(max_length=50, blank=True, null=True)
    confidence = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    generated_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'fact_pros_cons'

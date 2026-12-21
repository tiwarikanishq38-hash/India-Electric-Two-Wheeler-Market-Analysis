-- SQLite. The Python runner creates tables first. These views can be rerun.
CREATE UNIQUE INDEX IF NOT EXISTS month_region ON monthly(id,month);
CREATE UNIQUE INDEX IF NOT EXISTS region_key ON regions(id);
CREATE UNIQUE INDEX IF NOT EXISTS product_key ON variants(variant_id);
CREATE UNIQUE INDEX IF NOT EXISTS quote_key ON prices(price_id);
DROP VIEW IF EXISTS growth_leaders;
CREATE VIEW growth_leaders AS
WITH years AS (
 SELECT id,financial_year,sum(e2w) units,sum(all2w) total
 FROM monthly WHERE financial_year IN ('FY25','FY26')
 GROUP BY id,financial_year HAVING count(*)=12
), paired AS (
 SELECT *,lag(units) OVER(PARTITION BY id ORDER BY financial_year) prior FROM years
)
SELECT r.name, p.units, p.prior, p.units-p.prior AS added,
 round(100.0*(p.units-p.prior)/nullif(p.prior,0),2) growth_pct,
 round(100.0*p.units/nullif(p.total,0),2) penetration_pct,
 rank() OVER(ORDER BY p.units-p.prior DESC) AS gain_rank
FROM paired p JOIN regions r ON p.id=r.id WHERE p.financial_year='FY26';

DROP VIEW IF EXISTS concentration;
CREATE VIEW concentration AS
SELECT period, sum(registered_units) five_units, max(market_units) national_units,
 round(100.0*sum(registered_units)/max(market_units),2) five_share_pct
FROM manufacturer_trend GROUP BY period;

DROP VIEW IF EXISTS grant_impact;
CREATE VIEW grant_impact AS
SELECT years, annual_km,
 round(max(CASE WHEN grant_inr=0 THEN ev_saving_inr END)) no_grant_inr,
 round(max(CASE WHEN grant_inr=5000 THEN ev_saving_inr END)) full_grant_inr
FROM tco GROUP BY years,annual_km;

-- Example queries to run in a SQLite client:
-- SELECT * FROM growth_leaders ORDER BY gain_rank LIMIT 10;
-- SELECT * FROM concentration ORDER BY period;
-- SELECT * FROM grant_impact WHERE years=5 ORDER BY annual_km;

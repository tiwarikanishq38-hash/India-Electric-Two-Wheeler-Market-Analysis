-- India electric two-wheelers | SQLite | December 2026 project snapshot
-- Run against a copy of input/market.sqlite. Each view has a unique prefix.
-- The views keep percentage values on a 0 to 100 scale. pp means percentage points.

-- 01 | Build fiscal totals from monthly records, excluding incomplete years.
CREATE VIEW IF NOT EXISTS q01_state_year AS
SELECT m.id, r.name, m.financial_year AS fy, SUM(m.e2w) AS units,
       SUM(m.all2w) AS all_units, 100.0*SUM(m.e2w)/NULLIF(SUM(m.all2w),0) AS penetration_pct,
       SUM(m.e2w_basis='zero_by_exact_national_reconciliation') AS reconciled_months
FROM monthly AS m JOIN regions AS r ON r.id=m.id
GROUP BY m.id,r.name,m.financial_year
HAVING COUNT(*)=12 AND COUNT(DISTINCT m.month)=12;

-- 02 | Which years show adoption gains in the wider geographic panel?
CREATE VIEW IF NOT EXISTS q02_panel_trend AS
WITH totals AS (
 SELECT fy, COUNT(*) AS regions, SUM(units) AS units, SUM(all_units) AS all_units,
        100.0*SUM(units)/NULLIF(SUM(all_units),0) AS penetration_pct
 FROM q01_state_year GROUP BY fy
)
SELECT *, 100.0*(units-LAG(units) OVER w)/NULLIF(LAG(units) OVER w,0) AS growth_pct,
       penetration_pct-LAG(penetration_pct) OVER w AS adoption_change_pp
FROM totals WINDOW w AS (ORDER BY fy);

-- 03 | Compare the four different ways to rank a market.
CREATE VIEW IF NOT EXISTS q03_state_ranks AS
WITH base AS (
 SELECT a.id,a.name,a.units,b.units AS prior_units,a.units-b.units AS added,
        100.0*(a.units-b.units)/NULLIF(b.units,0) AS growth_pct,
        a.penetration_pct,a.penetration_pct-b.penetration_pct AS adoption_change_pp
 FROM q01_state_year a JOIN q01_state_year b ON a.id=b.id
 WHERE a.fy='FY26' AND b.fy='FY25'
)
SELECT *, RANK() OVER(ORDER BY units DESC) AS size_rank,
       RANK() OVER(ORDER BY added DESC) AS added_rank,
       CASE WHEN growth_pct IS NOT NULL THEN RANK() OVER(ORDER BY growth_pct DESC) END AS growth_rank,
       RANK() OVER(ORDER BY penetration_pct DESC) AS adoption_rank
FROM base;

-- 04 | Decompose growth holding FY25 penetration fixed. This is an accounting identity.
CREATE VIEW IF NOT EXISTS q04_growth_drivers AS
WITH effects AS (
 SELECT a.id,a.name,a.units-b.units AS added,
        (a.all_units-b.all_units)*1.0*b.units/NULLIF(b.all_units,0) AS market_effect
 FROM q01_state_year a JOIN q01_state_year b ON a.id=b.id
 WHERE a.fy='FY26' AND b.fy='FY25'
)
SELECT *, added-market_effect AS adoption_effect FROM effects;

-- 05 | Update the signal using equal April-November windows only.
CREATE VIEW IF NOT EXISTS q05_matched_apr_nov AS
WITH p AS (
 SELECT id,substr(month,1,4) AS yr,SUM(e2w) AS units,
        100.0*SUM(e2w)/NULLIF(SUM(all2w),0) AS pct
 FROM monthly WHERE substr(month,6,2) BETWEEN '04' AND '11'
 GROUP BY id,substr(month,1,4) HAVING COUNT(DISTINCT month)=8
)
SELECT a.id,r.name,b.units AS units_2025,a.units AS units_2026,
       a.pct AS penetration_2026_pct,a.pct-b.pct AS adoption_change_pp
FROM p a JOIN p b ON a.id=b.id JOIN regions r ON r.id=a.id
WHERE a.yr='2026' AND b.yr='2025';

-- 06 | Recompute base score from the seven Phase III percentiles.
-- The source already reverses the largest manufacturer share percentile.
CREATE VIEW IF NOT EXISTS q06_priority AS
WITH weighted AS (
 SELECT id, units*.30 + adoption*.20 + annual_gain*.15 + recent_gain*.10
        + income*.10 + charging*.10 + largest_named*.05 AS score,
        income AS income_percentile,charging AS charging_percentile
 FROM score_scenarios WHERE scenario='base'
), ranked AS (
 SELECT *, RANK() OVER(ORDER BY score DESC) AS base_rank FROM weighted
)
SELECT b.id,r.name,b.score,b.base_rank,d.rank AS demand_rank,
       b.base_rank-d.rank AS places_lost,b.income_percentile,b.charging_percentile
FROM ranked b JOIN regions r ON b.id=r.id
JOIN score_scenarios d ON b.id=d.id AND d.scenario='demand';

-- 07 | Keep unscored regions visible. A missing score cannot be treated as zero.
CREATE VIEW IF NOT EXISTS q07_market_screen AS
SELECT a.*,b.market_effect,b.adoption_effect,p.base_rank,p.demand_rank,
       m.adoption_change_pp AS recent_change_pp,
       CASE WHEN p.id IS NULL THEN 'Outside matched universe' ELSE 'Matched' END AS scope
FROM q03_state_ranks a JOIN q04_growth_drivers b USING(id)
LEFT JOIN q06_priority p USING(id) LEFT JOIN q05_matched_apr_nov m USING(id);

-- 08 | Manufacturer share movement using one main FADA snapshot per year.
CREATE VIEW IF NOT EXISTS q08_brand_shifts AS
WITH x AS (
 SELECT s.period AS fy,m.maker_id,m.name,m.brand,t.registered_units AS units,
        s.market_units,100.0*t.registered_units/NULLIF(s.market_units,0) AS share_pct
 FROM manufacturer_trend t JOIN manufacturers m USING(maker_id)
 JOIN snapshots s USING(snapshot_id) WHERE s.status='main'
)
SELECT *,RANK() OVER(PARTITION BY fy ORDER BY units DESC) AS rank_among_five,
       units-LAG(units) OVER w AS added,share_pct-LAG(share_pct) OVER w AS change_pp
FROM x WINDOW w AS (PARTITION BY maker_id ORDER BY fy);

-- 09 | Count the national denominator once. Other firms remain in the market.
CREATE VIEW IF NOT EXISTS q09_concentration AS
SELECT fy,MAX(market_units) AS national_units,SUM(units) AS tracked_units,
       MAX(market_units)-SUM(units) AS other_units,
       100.0*SUM(units)/MAX(market_units) AS tracked_share_pct,
       100.0*SUM(CASE WHEN rank_among_five<=2 THEN units ELSE 0 END)/MAX(market_units) AS top_two_tracked_pct
FROM q08_brand_shifts GROUP BY fy
HAVING COUNT(DISTINCT maker_id)=5 AND COUNT(DISTINCT market_units)=1;

-- 10 | Bridge the FY26 coverage gap. Never use one series as the other's denominator.
CREATE VIEW IF NOT EXISTS q10_coverage AS
SELECT p.fy,p.units AS panel_units,f.national_units AS fada_units,
       p.units-f.national_units AS gap,t.units AS telangana,
       p.units-f.national_units-t.units AS residual
FROM q02_panel_trend p JOIN q09_concentration f USING(fy)
JOIN q01_state_year t ON t.fy=p.fy AND t.id='TS' WHERE p.fy='FY26';

-- 11 | Benchmark only Phase II's selected ex-showroom observations.
CREATE VIEW IF NOT EXISTS q11_product_benchmark AS
SELECT m.name,v.variant_id,v.model,p.price_id,p.inr,p.incentives,p.listing_month,
       v.battery_kwh,v.claimed_range_km,v.range_basis,v.top_speed_kmh,
       v.charge_start_pct,v.charge_end_pct,v.charge_minutes,
       w.standard_battery_years,w.standard_battery_km,w.terms,
       1.0*p.inr/NULLIF(v.claimed_range_km,0) AS price_per_claimed_km,
       p.source_id AS price_source,v.source_id AS spec_source,w.source_id AS warranty_source
FROM prices p JOIN variants v USING(variant_id) JOIN manufacturers m USING(maker_id)
LEFT JOIN warranties w USING(warranty_id)
WHERE p.dec_reference=1 AND p.price_basis='listed_ex_showroom';

-- 12 | Where is ex-showroom coverage incomplete? Distinguish multiple prices.
CREATE VIEW IF NOT EXISTS q12_price_coverage AS
WITH counts AS (
 SELECT variant_id,COUNT(*) AS observations,SUM(price_basis='listed_ex_showroom') AS listed
 FROM prices GROUP BY variant_id
)
SELECT m.name,COUNT(*) AS variants,COUNT(p.variant_id) AS with_any_quote,
       SUM(CASE WHEN p.listed>0 THEN 1 ELSE 0 END) AS with_listed_price,
       SUM(CASE WHEN p.observations>1 THEN 1 ELSE 0 END) AS multiple_quotes
FROM variants v JOIN manufacturers m USING(maker_id)
LEFT JOIN counts p USING(variant_id) GROUP BY m.maker_id,m.name;

-- 13 | Reverse explicit PM support only where a separate line exists.
CREATE VIEW IF NOT EXISTS q13_invoice_bridge AS
WITH inv AS (
 SELECT source_id,SUM(signed_inr) AS invoice,
        SUM(CASE WHEN item='pm' THEN signed_inr END) AS pm_line,
        SUM(CASE WHEN item='discount' THEN signed_inr ELSE 0 END) AS promo_line
 FROM price_lines GROUP BY source_id
)
SELECT l.source_id,COALESCE(v.model,l.variant_id) AS model,l.city,l.month,
       i.invoice,i.pm_line,i.promo_line,i.invoice-i.pm_line AS reverse_pm,
       i.invoice-i.pm_line-i.promo_line AS reverse_pm_and_promo,
       i.invoice-l.listed_onroad_inr AS reconciliation_error
FROM inv i JOIN listings l USING(source_id) LEFT JOIN variants v USING(variant_id);

-- 14 | Flag inconsistent reported counts. Dates and scopes still require review.
CREATE VIEW IF NOT EXISTS q14_network_evidence AS
SELECT n.*,m.name, COUNT(*) OVER w AS observations,
       CASE WHEN MIN(reported_count) OVER w<>MAX(reported_count) OVER w
            THEN 'Review scope and dates' ELSE 'Retain qualifier' END AS treatment
FROM network n JOIN manufacturers m USING(maker_id)
WINDOW w AS (PARTITION BY maker_id,geography,metric);

-- 15 | Compare holding periods, annual travel and purchase assistance.
CREATE VIEW IF NOT EXISTS q15_ownership AS
SELECT years,annual_km,
       MAX(CASE WHEN grant_inr=0 THEN ice_partial_inr-ev_partial_inr END) AS no_grant,
       MAX(CASE WHEN grant_inr=2500 THEN ice_partial_inr-ev_partial_inr END) AS half_grant,
       MAX(CASE WHEN grant_inr=5000 THEN ice_partial_inr-ev_partial_inr END) AS full_grant,
       MAX(CASE WHEN grant_inr=0 THEN annual_km_to_parity END) AS parity_km_no_grant
FROM tco GROUP BY years,annual_km HAVING COUNT(DISTINCT grant_inr)=3;

-- 16 | Rank the effect of each sensitivity relative to the no-grant baseline.
CREATE VIEW IF NOT EXISTS q16_downside AS
WITH baseline AS (SELECT ev_saving_inr AS savings FROM sensitivity WHERE "case"='No grant')
SELECT s."case" AS scenario,s.annual_km,s.years,s.ev_saving_inr,
       s.ev_saving_inr-b.savings AS difference_inr,
       CASE WHEN s.ev_saving_inr<0 THEN 'Petrol lower' WHEN s.ev_saving_inr=0 THEN 'Tie'
            ELSE 'Electric lower' END AS partial_cost_result
FROM sensitivity s CROSS JOIN baseline b;

-- 17 | Keep hypotheses distinct from the observed Bengaluru EV listings.
CREATE VIEW IF NOT EXISTS q17_offer_test AS
SELECT p.hypothetical_onroad_inr,p.years,p.annual_km_parity,p.advantage_inr_at_8000,
       p.hypothetical_onroad_inr-l.listed_onroad_inr AS premium_vs_listed_konarc,
       p.hypothetical_onroad_inr-c.reverse_explicit_pm_only_inr AS premium_vs_chetak_no_grant
FROM price_tests p JOIN listings l ON l.source_id='C5' JOIN listings c ON c.source_id='C2';

-- 18 | Preserve the issuer definition. Avoid adding the Ola segment to its group.
CREATE VIEW IF NOT EXISTS q18_issuer_economics AS
SELECT company_scope,period,operating_revenue_cr,issuer_gross_cr,ebitda_cr,
       ebitda_pct,definition,sources,
       CASE WHEN company_scope LIKE 'Ola%' THEN 'Overlapping group and auto scopes'
            WHEN company_scope='Ather' THEN 'Check total income denominator'
            ELSE 'Diversified operations' END AS limitation
FROM financials;

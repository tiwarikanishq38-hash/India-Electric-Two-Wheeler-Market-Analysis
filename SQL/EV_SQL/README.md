# India electric two-wheelers | SQL decision portfolio

**Decision** • Validate a regular commuter offer in Bengaluru before committing manufacturing capital. Keep Madhya Pradesh on the comparison list. No primary customer responses or entrant cost quotations are available.

## Open in VS Code
Extract EV_SQL directly inside your project SQL folder. Open 03_SQL_Portfolio.ipynb, select your Python kernel and choose Run All. Python's sqlite3 runs the SQL locally. The notebook refreshes only EV_SQL/outputs and reads EV_SQL/input/market.sqlite, a bundled copy from the preceding Python analysis. Close the output database in other tools before rebuilding. The input copy is frozen for reproducibility. To analyse a newer snapshot, first validate its schema and update snapshot-specific checks. Save local edits to output files elsewhere.

Alternatively, from this folder run python run_sql.py with Python 3.10 or newer. The notebook also uses pandas. All 18 CSV results and the built database are included. Open portfolio.sql for the view definitions. outputs/checks.csv contains 24 controls on the SQL data and results. The checks compare with the previous pandas workflow and source tables, so they test implementation consistency rather than independently verifying the underlying research.

## Results worth discussing

1. **The growth leader is sensitive to the metric.** FY26 Maharashtra led in volume, Kerala in penetration, Sikkim in percentage growth from one registration, and Madhya Pradesh in incremental registrations. MP added 40,711 units, just 910 ahead of Tamil Nadu. Holding prior penetration constant, overall market expansion accounts for about 4,667 units and changing penetration for 36,044. This is an arithmetic decomposition. It cannot identify a policy or customer cause.
2. **The follow-up window matters.** April–November 2026 adoption rose 4.59 percentage points year on year in Karnataka and 3.66 in MP. The matched 17-market framework puts MP fourth on demand and eighth overall. The income and charging proxies are relatively weak. Neither measures accessible household charging or individual budgets.
3. **Five brands retain most registrations.** Their combined share moved from 86.32% in FY25 to 84.08% in FY26. Ather and Hero gained share while Ola declined. The wider panel has 65,996 more FY26 registrations than the FADA series. Telangana accounts for 63,725, leaving 2,271 unresolved. Use one denominator per series.
4. **Petrol savings do not establish a price advantage over EVs.** The INR 125,000 offer has a five-year modelled advantage of INR 45,623 against a new Activa at 8,000 km/year. It costs INR 17,057 more upfront than the listed Konarc. The difference in alternatives and time horizons matters. The proposed price is hypothetical. For the Chetak, the five-year no-grant savings fall from INR 48,042 to a loss of INR 9,377 under combined stress.

## Data map

| Views | Unit of observation | Keys and limits |
|---|---|---|
| 01–02 | Region and fiscal year, then panel year | monthly.id → regions.id. FY23–26 cover April to March. Exclude incomplete years. |
| 03–05 | Region | FY26 vs FY25 and separate matched April–November windows. Zero prior units give null rates. |
| 06–07 | Scored market, then all regions | Missing score means outside the matched sample. Demand rank is from Phase III. Base score recomputes weighted percentiles. |
| 08–10 | Manufacturer-year, five-brand total, coverage bridge | manufacturer_trend joins makers and snapshots. One national denominator per year. |
| 11–12 | Selected quote and manufacturer | prices.variant_id → variants.variant_id. Join warranty terms and manufacturer. Multiple quotes may relate to one variant. |
| 13–14 | Invoice and network observation | Aggregate signed lines before joining. No explicit PM line means unknown treatment. Network definitions may overlap. |
| 15–17 | TCO comparison, sensitivity case, price hypothesis | Positive INR = petrol cost less EV cost. No resale, renewal insurance, financing, battery work, setup or downtime. |
| 18 | Issuer scope and period | Group and segment overlap. Never infer an individual EV's contribution from company EBITDA. |

Phase II competitor sources, III geographic sources and V commercial sources are separate tables in the database. Source IDs are local to each phase. The December 2026 evidence snapshot is supplied with the project. Percentages are stored on a 0–100 scale. The dashboard should use the named CSV for each visual without appending overlapping aggregates.

## Portfolio disclosure

This SQL implementation was developed with AI assistance. A defensible project description should distinguish running and reviewing the workflow from independent authorship. No external publication has been performed.

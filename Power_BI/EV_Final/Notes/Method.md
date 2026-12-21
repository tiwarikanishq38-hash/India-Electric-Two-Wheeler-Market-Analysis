# Scope and interpretation

This version uses a December 2026 project snapshot. The eight CSV files and snapshot.json mirror the embedded records. Editing them will not update the report. Measures.txt lists the DAX definitions. The source register preserves dates and limitations as recorded in the research databases. It includes background evidence as well as chart inputs. Blank dates indicate unavailable information.

## Data model

- Market filters Monthly by FY. The report covers 48 complete months from April 2022 to March 2026. Market comes from q02_panel_trend and Monthly aggregates the monthly table across regions. Adoption divides total electric registrations by all two-wheeler registrations. It is not an average of state percentages.
- Manufacturer filters Brands and Quotes through separate single-direction relationships on Maker. Brands uses q08_brand_shifts. Each year's market denominator repeats across manufacturers, so the share measure uses one denominator per year. Quotes joins q11_product_benchmark with listings. An unavailable battery warranty distance stays blank. Claimed ranges can use different tests.
- States uses q07_market_screen and FY26 denominators from q01_state_year. The rank reflects assumptions for 17 comparable markets. The other 19 lack comparable inputs. Neither rank establishes an unmet customer need.
- Riders holds nine combinations from q15_ownership. The three grant levels give 27 outcomes. Horizon provides years 0 to 8 for the chart. DAX evaluates the selected rider case at each elapsed year. A physical relationship would remove the intermediate years.
- The geographic panel covers 1,467,814 FY26 registrations. The FADA denominator is 1,401,818. Telangana explains 63,725 of the 65,996 difference. The remaining 2,271 are unresolved. The two series are separate. This model cannot report manufacturer shares by state.

## Buyer costs in Bengaluru

Activa Standard purchase price is ₹99,101. The Chetak C2501 no-grant price is ₹122,581, reversing ₹5,000 of assumed support in the ₹117,581 listing. The grant cases are illustrative. Petrol costs ₹111.68/litre at 54.4 km/litre. Electricity costs ₹7.77/kWh with 0.03 kWh/km consumption before 12% charging losses. Both scooters incur ₹2,789.40 annual maintenance.

Cash savings equal petrol cost less EV cost over the chosen term. Break-even distance is ₹23,480 divided by the per-km energy saving and years held. Payback in months assumes even travel and constant rates. The curve and payback use no support. The model excludes financing, resale, battery work, renewal insurance, installation and downtime. Use the separate Excel financial workbook for loan and stress tests. Rider savings cannot establish the manufacturer's profit.

## Evidence and checks

The package uses the existing project research, without a new external source audit. Checks covered JSON and model references, visual container bounds, relationship keys, monthly-to-annual totals, FY26 state totals, annual share movements and all 27 Excel scenarios. Power BI Desktop is needed to confirm DAX execution, interactive filtering and font fit.

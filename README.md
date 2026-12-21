# India’s electric two-wheeler market

End-to-end analysis of India's electric two-wheeler market using Python, SQL, Excel and Power BI, covering competitive intelligence, geographic opportunities and financial feasibility.

**Should a new scooter brand enter Bengaluru?** This case study compares registration trends, competitive pricing and rider costs to assess whether a manufacturer should commit capital.

**Decision**  
Test demand with replacement buyers in Bengaluru before funding a launch. Karnataka ranked first among 17 markets with comparable inputs. The study has no primary survey responses or confirmed entrant costs, so willingness to switch and manufacturer profit remain open questions.

[Market entry presentation (PowerPoint, 14 slides)](Final_Presentation/India_E2W_Market_Entry_Strategy.pptx) · [Decision brief](Research/India_E2W_Entry_Decision.pdf) · [Financial model](Excel_Models/India_E2W_Financial_Model.xlsx) · [Power BI guide](Power_BI/EV_Final/START_HERE.txt) · [SQL queries](SQL/EV_SQL/portfolio.sql) · [Python analysis](Python/EV_Analysis/run_analysis.py)

## What the evidence shows

| Question | Result | Interpretation |
|---|---|---|
| How quickly is adoption changing? | FY26 registrations reached 14,67,814, up 21.22%. Electric share reached 6.62%, up 0.44 percentage points. | Growth also reflects expansion of the wider two-wheeler market. |
| How concentrated is competition? | Five manufacturers held 84.08% of FADA registrations. TVS led at 24.36%. | A new brand needs a reason for buyers to switch. |
| Where did volume grow fastest in absolute terms? | Madhya Pradesh added 40,711, ahead of Tamil Nadu by 910. | It ranks fourth on demand and eighth under the broader scoring model. |
| When does an EV pay off? | At 8,000 km a year for five years, the Chetak saves an estimated ₹48,042 without a grant. At 3,000 km a year for three years, the Activa costs ₹7,388 less. | Mileage and holding period can reverse the result. |

![Market shares for five manufacturers](Python/EV_Analysis/Results/03_shares.png)

## Explore the project

- **Power BI** has five pages. Open the complete [project folder](Power_BI/EV_Final) in Power BI Desktop via EV.pbip and refresh. The report reloads an embedded snapshot. [Model notes](Power_BI/EV_Final/Notes/Method.md) explain relationships and [DAX measures](Power_BI/EV_Final/Notes/Measures.txt).
- **Excel** compares purchase cost, financing and break-even distance. The 27 cash cases vary annual travel, holding period and grants. The no-grant price reverses the ₹5,000 support in the Chetak listing. Cash scenarios exclude financing, resale, insurance renewals, battery work, charging installation and downtime.
- **Python** checks 2,124 region-month observations from January 2022 through November 2026. The dashboard uses the 48 months in complete fiscal years from April 2022 through March 2026.
- **SQL** builds 18 SQLite views. Review the [coverage reconciliation](SQL/EV_SQL/outputs/q10_coverage.csv), [state screen](SQL/EV_SQL/outputs/q07_market_screen.csv) and [downside scenarios](SQL/EV_SQL/outputs/q16_downside.csv).

## Reproduce the analysis

Run these commands from the repository root in a dedicated Python 3.12 or 3.13 environment. The scripts replace generated results and the SQL input snapshot inside this project. Close open SQLite viewers first.

```shell
python -m pip install -r requirements.txt
python reproduce.py
```

The Python and SQL results are bundled for readers who prefer to inspect the outputs. The Excel and Power BI files are separate snapshots. Rerunning Python does not rewrite them.

## Sources and limitations

[Source register](Power_BI/EV_Final/Notes/Source_Register.csv) and [KPI dictionary](Raw_Data/India_E2W_KPI_Dictionary.csv). Source IDs are local to each research phase. The study uses a December 2026 snapshot. Listings are indicative and can differ from transaction prices.

FADA covers 14,01,818 electric registrations in FY26. The geographic series includes 65,996 more. Telangana accounts for 63,725 of the difference, leaving 2,271 unresolved. Manufacturer shares use FADA only. The state panel does not establish brand share by state.

AI assisted with code, modelling and presentation. The validation checks test consistency within the supplied data. They do not independently verify every source or establish unmet demand.

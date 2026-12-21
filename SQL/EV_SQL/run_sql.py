"""Run with Python 3.10+ and SQLite 3.25+. No third-party packages required."""
import csv, sqlite3, re, os
from pathlib import Path
from contextlib import closing

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
orders = ['fy,id','fy','added_rank,name','adoption_effect DESC','adoption_change_pp DESC',
          'base_rank,name','added_rank,name','fy,rank_among_five','fy','fy','inr','name',
          'invoice','network_id','years,annual_km','difference_inr','hypothetical_onroad_inr','period,company_scope']

def run():
    source=ROOT/'input'/'market.sqlite'
    statements=(ROOT/'portfolio.sql').read_text(encoding='utf-8')
    views=re.findall(r'CREATE VIEW IF NOT EXISTS (q\d\d_\w+)', statements)
    if len(views)!=len(orders):
        raise ValueError("View list changed. Update the output ordering first.")
    checks=[]
    with closing(sqlite3.connect(':memory:')) as db:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src:
            src.backup(db)
        db.executescript(statements)
        def verify(label,sql,expected=0):
            observed=db.execute(sql).fetchone()[0]
            checks.append([label,observed,expected,'PASS' if observed==expected else 'FAIL'])
        verify('Database integrity','PRAGMA integrity_check','ok')
        verify('Complete state-year keys','SELECT count(*) FROM q01_state_year',144)
        verify('Annual totals vs Python','''SELECT count(*) FROM annual a LEFT JOIN q01_state_year q
        ON a.id=q.id AND a.financial_year=q.fy WHERE q.units IS NULL OR a.e2w<>q.units OR a.all2w<>q.all_units''')
        verify('Growth vs Python','''SELECT count(*) FROM fy26_markets f LEFT JOIN q03_state_ranks q USING(id)
        WHERE q.added IS NULL OR f.gain_units<>q.added OR abs(f.penetration_pct-q.penetration_pct)>0.00001''')
        verify('Market and adoption components vs Python','''SELECT count(*) FROM fy26_markets f LEFT JOIN q04_growth_drivers q USING(id)
        WHERE q.market_effect IS NULL OR abs(q.market_effect-f.market_effect)>0.00001 OR abs(q.adoption_effect-f.adoption_effect)>0.00001''')
        verify('Matched months vs Phase III','''SELECT count(*) FROM score_inputs s LEFT JOIN q05_matched_apr_nov q USING(id)
        WHERE q.id IS NULL OR abs(s.recent_gain-q.adoption_change_pp)>0.00001''')
        verify('Matched markets','SELECT count(*) FROM q06_priority',17)
        verify('Model ranks vs Python','''SELECT count(*) FROM q06_priority q JOIN fy26_markets f USING(id)
        WHERE base_rank<>rank_base OR demand_rank<>rank_demand''')
        verify('Panel coverage','SELECT count(*) FROM q07_market_screen',36)
        verify('Shares vs Python','''SELECT count(*) FROM manufacturer_trend m LEFT JOIN q08_brand_shifts q
        ON q.fy=m.period AND q.maker_id=m.maker_id WHERE q.units IS NULL OR abs(q.share_pct-m.share_pct)>0.00001''')
        verify('Main concentration totals','''SELECT count(*) FROM q09_concentration q JOIN snapshots s ON s.period=q.fy
        WHERE s.status='main' AND s.five_units_calc<>q.tracked_units''')
        verify('Unresolved coverage difference retained','SELECT residual FROM q10_coverage',2271)
        verify('One reference per manufacturer','SELECT count(DISTINCT name) FROM q11_product_benchmark',5)
        verify('Total variant count','SELECT sum(variants) FROM q12_price_coverage',46)
        verify('Distinct priced variants','SELECT sum(with_any_quote) FROM q12_price_coverage',37)
        verify('Six invoice totals','SELECT count(*) FROM q13_invoice_bridge WHERE reconciliation_error=0',6)
        verify('Explicit grant reversals','''SELECT count(*) FROM q13_invoice_bridge q JOIN listings l USING(source_id)
        WHERE q.reverse_pm IS NOT l.reverse_explicit_pm_only_inr''')
        verify('Network rows preserved','SELECT count(*) FROM q14_network_evidence',15)
        verify('Nine three-grant comparisons','SELECT count(*) FROM q15_ownership',9)
        verify('Savings vs all 27 Python cases','''SELECT count(*) FROM tco t JOIN q15_ownership q USING(years,annual_km)
        WHERE abs(t.recalculated_saving-CASE grant_inr WHEN 0 THEN no_grant WHEN 2500 THEN half_grant ELSE full_grant END)>0.01''')
        verify('Sensitivity cases','SELECT count(*) FROM q16_downside',19)
        verify('Sensitivity vs recalculation','SELECT count(*) FROM sensitivity WHERE abs(ev_saving_inr-recalculated_saving)>0.01')
        verify('Price scenarios','SELECT count(*) FROM q17_offer_test',4)
        verify('Issuer scopes and periods','SELECT count(*) FROM q18_issuer_economics',8)
        with (OUT/'checks.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(['test','observed','expected','status'])
            writer.writerows(checks)
        if any(row[3]=='FAIL' for row in checks):
            raise ValueError('Review outputs/checks.csv. Existing results have not been refreshed.')
        for view,sort in zip(views,orders):
            cursor=db.execute(f'SELECT * FROM {view} ORDER BY {sort}')
            with (OUT/(view+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
                writer=csv.writer(f)
                writer.writerow([x[0] for x in cursor.description])
                writer.writerows(cursor)
        tmp=OUT/'portfolio.build.sqlite'
        with closing(sqlite3.connect(tmp)) as dest:
            db.backup(dest)
        os.replace(tmp,OUT/'portfolio.sqlite')
    print(f'{len(views)} SQL views | {len(checks)} checks passed | {OUT}')
if __name__=='__main__':
    run()

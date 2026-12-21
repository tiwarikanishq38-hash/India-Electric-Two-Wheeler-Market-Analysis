"""India E2W | Four reproducible analysis stages, using the project's raw JSON files."""
from pathlib import Path
import json, sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

here = Path(__file__).resolve().parent
root = next((p for p in [here,*here.parents] if (p/'Raw_Data').is_dir()),None)
if root is None:
    raise FileNotFoundError('Extract EV_Analysis under your project Python folder alongside Raw_Data.')
out = here/'Results'
out.mkdir(exist_ok=True)
def read(name):
    return json.loads((root/'Raw_Data'/('India_E2W_'+name+'.json')).read_text(encoding='utf-8-sig'))
g,c,v = map(read,['Geographic_Database','Competitor_Database','Commercial_Evidence'])
def frame(doc,key):
    return pd.DataFrame(doc[key])
results, audit = {}, []
def check(label,ok):
    audit.append((label,'PASS' if ok else 'FAIL'))
    if not ok:
        raise ValueError(label)
def keep(name,table):
    results[name]=table.reset_index(drop=True)

# 1. Validate the panel and explain missing values without imputing growth.
regions=frame(g,'regions')
m=frame(g,'monthly').sort_values(['id','month']).reset_index(drop=True)
m['month']=pd.to_datetime(m.month,format='%Y-%m')
check('36 unique regions',len(regions)==36 and regions.id.is_unique and regions.id.notna().all())
check('59 consecutive months for every region',set(m.id)==set(regions.id) and
      not m.duplicated(['id','month']).any() and m.groupby('id').size().eq(59).all()
      and set(m.month)==set(pd.date_range('2022-01-01','2026-11-01',freq='MS')))
check('Fiscal labels follow April to March',m.financial_year.eq('FY'+((m.month.dt.year+(m.month.dt.month>=4).astype(int))%100).astype(str)).all())
check('Valid registration counts',((m.e2w>=0)&(m.all2w>0)&(m.e2w<=m.all2w)).all())
check('Monthly penetration reconciles',np.allclose(m.penetration_pct,100*m.e2w/m.all2w,atol=.00001))
for col in ['e2w','all2w']:
    prev=m.groupby('id')[col].shift(12)
    calc=(m[col]/prev.replace(0,np.nan)-1)*100
    check(col+' growth and null positions',np.allclose(calc,m['yoy_'+col+'_pct'],atol=.00001,equal_nan=True))
    m[col+'_growth_basis']=np.select([prev.isna(),prev.eq(0)],['no_prior_year','zero_prior_year'],'comparable')
m['month']=m.month.dt.strftime('%Y-%m')
keep('regions',regions)
keep('monthly',m)
# Avoid copying overlapping commercial II/III extracts into the source tables.
for phase,doc in [('II',c),('III',g),('V',v)]:
    keep('sources_'+phase,frame(doc,'sources'))

# 2. Build annual results from complete fiscal years only.
a=m.groupby(['id','financial_year'],as_index=False).agg(months=('month','size'),e2w=('e2w','sum'),all2w=('all2w','sum'))
a=a[a.months.eq(12)].sort_values(['id','financial_year']).copy()
check('Four complete years per region',len(a)==144 and set(a.financial_year)=={'FY23','FY24','FY25','FY26'})
a['penetration_pct']=100*a.e2w/a.all2w
a['previous_units']=a.groupby('id').e2w.shift().astype('Int64')
a['gain_units']=a.e2w-a.previous_units
a['growth_pct']=100*a.gain_units/a.previous_units.replace(0,pd.NA)
a['adoption_change_pp']=a.groupby('id').penetration_pct.diff()
a['market_effect']=a.groupby('id').all2w.diff()*a.groupby('id').penetration_pct.shift()/100
a['adoption_effect']=a.gain_units-a.market_effect
a=a.merge(regions,on='id',validate='many_to_one')
ref=frame(g,'periods').rename(columns={'period':'financial_year'})
paired=a.merge(ref,on=['id','financial_year'],validate='one_to_one')
check('All 144 region-years match published panel',len(paired)==144 and
      (paired.e2w_x==paired.e2w_y).all() and (paired.all2w_x==paired.all2w_y).all())
keep('annual',a)
fy26=a[a.financial_year.eq('FY26')].copy()
for col in ['e2w','gain_units','growth_pct','penetration_pct']:
    fy26[col+'_rank']=fy26[col].rank(ascending=False,method='min').astype('Int64')
# Rebuild the Phase III weighted percentiles on the 17 complete cases.
fields=g['score_fields']
ind=frame(g,'indicators').set_index('id')[fields].dropna()
check('17 scored markets',len(ind)==17)
percentiles=(ind.rank(method='average')-1)*100/(len(ind)-1)
percentiles['largest_named']=100-percentiles.largest_named
scores=frame(g,'scores')
for case,weights in g['weights'].items():
    calc=percentiles.dot(np.array(weights)/100).round(6)
    expected=scores[scores.scenario.eq(case)].set_index('id').loc[ind.index]
    check(case+' scores and ranks',np.allclose(calc,expected.score) and
          calc.rank(method='min',ascending=False).eq(expected['rank']).all())
keep('score_inputs',frame(g,'indicators'))
keep('score_scenarios',scores)
keep('weights',pd.DataFrame(g['weights'],index=fields).rename_axis('metric').reset_index())
wide=scores.pivot(index='id',columns='scenario',values='rank').add_prefix('rank_')
fy26=fy26.join(wide,on='id').sort_values('gain_units',ascending=False)
keep('fy26_markets',fy26)
keep('focus_states',fy26[fy26.id.isin(['MP','MH','KA','TN','KL','UP'])].sort_values('rank_base'))

# 3. Use one FADA vintage per fiscal year. Never add national and state panel totals.
makers=frame(c,'manufacturers')
snap=frame(c,'snapshots').query("status=='main'")
brand=frame(c,'registrations').merge(snap[['snapshot_id','period','market_units']],on='snapshot_id',validate='many_to_one')
brand=brand.merge(makers,on='maker_id',validate='many_to_one').sort_values(['maker_id','period'])
check('Five manufacturers per main year',len(brand)==15 and not brand.duplicated(['period','maker_id']).any())
check('Reported shares reconcile',np.allclose(brand.share_pct,100*brand.registered_units/brand.market_units,atol=.00001))
brand['share_change_pp']=brand.groupby('maker_id').share_pct.diff()
brand['unit_change']=brand.groupby('maker_id').registered_units.diff()
keep('manufacturer_trend',brand)
keep('manufacturers',makers)
keep('snapshots',frame(c,'snapshots'))
for name in ['network','warranties','variants','prices']:
    keep(name,frame(c,name))
pr=results['prices']
products=results['variants']
check('Unique variant and quote keys',products.variant_id.is_unique and pr.price_id.is_unique)
check('Every price has a product',pr.variant_id.isin(products.variant_id).all())
bench=pr.merge(products[['variant_id','model','maker_id','battery_kwh','claimed_range_km','range_basis','warranty_id']],on='variant_id',validate='many_to_one')
bench['inr_per_claimed_km']=(bench.inr/bench.claimed_range_km.where(bench.claimed_range_km.gt(0))).where(bench.price_basis.eq('listed_ex_showroom'))
keep('product_quotes',bench)
for key in ['financials','local_context','listings','price_lines','price_tests','cost_evidence']:
    keep(key,frame(v,key))
quotes=results['listings'].set_index('source_id')
check('On-road quote lines reconcile',results['price_lines'].groupby('source_id').signed_inr.sum().eq(quotes.listed_onroad_inr).all())
ice=quotes.loc['C1','listed_onroad_inr']
ev=quotes.loc['C2','reverse_explicit_pm_only_inr']
ka=results['local_context'].set_index('id').loc['KA']
p=v['inputs']
spread=ka.petrol_inr_l/p['ice_kmpl']-ka.domestic_average_inr_kwh*p['assumed_pack_kwh_km']/(1-p['assumed_loss_fraction'])
tco=frame(v,'partial_tco')
tco['recalculated_saving']=tco.years*tco.annual_km*spread-(ev-ice-tco.grant_inr)
check('27 cash TCO cases',len(tco)==27 and np.allclose(tco.recalculated_saving,tco.ev_saving_inr,atol=.01,rtol=0))
s=frame(v,'sensitivity')
s['recalculated_saving']=s.years*s.annual_km*(s.petrol_inr_l/s.km_l-s.electricity_inr_kwh*s.pack_kwh_km/(1-s.loss_fraction))-(ev-ice+s.premium_change_inr-s.benefit_inr+s.years*s.extra_ev_upkeep_inr_year)
check('19 sensitivity cases',len(s)==19 and np.allclose(s.recalculated_saving,s.ev_saving_inr,atol=.01,rtol=0))
keep('tco',tco)
keep('sensitivity',s)

# 4. Export, cross-check with SQL, and build a chart pack.
sql = (here/'analysis.sql').read_text(encoding='utf-8')
with sqlite3.connect(':memory:') as db:
    for name,df in results.items():
        df.to_sql(name,db,index=False)
    db.executescript(sql)
    sql_result=pd.read_sql_query('SELECT * FROM growth_leaders ORDER BY added DESC',db)
    check('SQL matches pandas for 36 changes',sql_result.added.tolist()==fy26.gain_units.tolist())
    pd.DataFrame(audit,columns=["test","status"]).to_sql("audit",db,index=False)
    with sqlite3.connect(out/'market.sqlite') as dest:
        db.backup(dest)
keep('audit',pd.DataFrame(audit,columns=['test','status']))
keep('column_profile',pd.DataFrame([(k,col,str(df[col].dtype),df[col].isna().sum(),df[col].nunique())
     for k,df in results.items() for col in df],columns=['table_name','field','dtype','nulls','distinct_non_null']))
for name,df in results.items():
    df.to_csv(out/(name+'.csv'),index=False,encoding='utf-8-sig',float_format='%.10g')

navy,teal,orange='#17354b','#00796d','#b95420'
def chart(title,subtitle):
    fig,ax=plt.subplots(figsize=(10,5.6))
    fig.subplots_adjust(left=.18,right=.94,bottom=.20,top=.78)
    fig.text(.045,.90,title,size=17,weight='bold',color=navy)
    fig.text(.045,.835,subtitle,size=11,color=teal)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,colors=navy,pad=6)
    ax.set_axisbelow(True)
    return fig,ax
def finish(fig,file,source):
    fig.text(.045,.04,source,fontsize=9,color='#526576')
    fig.savefig(out/(file+'.png'),dpi=160)
    plt.close(fig)

fig,ax=chart('Madhya Pradesh added the most electric two-wheelers','FY26 registrations less FY25 registrations, top eight states and UTs by increase')
top=fy26.head(8).iloc[::-1]
bars=ax.barh(top.name,top.gain_units.astype(int),color=[orange if x=='MP' else teal for x in top.id],height=.65)
ax.bar_label(bars,labels=[f'{n:,}' for n in top.gain_units],padding=6,color=navy)
ax.set_xlim(0,top.gain_units.max()*1.2)
ax.set_xticks([])
finish(fig,'01_growth','Phase III geographic panel   /   Annual totals aggregate April through March. Counts are registrations.')
fig,ax=chart('Market size and adoption point to different leaders','FY26 registrations versus electric share of all two-wheelers, 36 states and UTs')
ax.scatter(fy26.e2w,fy26.penetration_pct,color='#a9c3cc',s=50)
for row in results['focus_states'].itertuples():
    color=orange if row.id=='MP' else teal
    ax.scatter(row.e2w,row.penetration_pct,color=color,s=75)
    ax.annotate(row.name,(row.e2w,row.penetration_pct),xytext=(6,7 if row.id!='MP' else -16),textcoords='offset points',color=navy,fontsize=9)
ax.set(xlim=(-6000,270000),ylim=(-.2,16),xlabel='Electric two-wheeler registrations',ylabel='Penetration (%)')
ax.xaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
ax.grid(alpha=.2)
finish(fig,'02_adoption','Phase III geographic panel   /   Each dot represents a state or UT. Six focus states are labelled.')
fig,ax=chart('TVS overtook Ola as the national registration leader','Market share of registered electric two-wheelers (%)')
for i,(maker,group) in enumerate(brand.groupby('name')):
    color=[teal,'#4d72a9','#7b547d',orange,navy][i]
    ax.plot(group.period,group.share_pct,marker='o',lw=2.5,color=color)
    ax.text(2.06,group.share_pct.iloc[-1],maker,va='center',color=color,fontsize=9)
ax.set_xlim(-.06,2.6)
ax.set_yticks(range(0,41,5))
ax.grid(axis='y',alpha=.2)
finish(fig,'03_shares','Phase II   /   Main FADA snapshots R24, R25 and R26 only. FY26 excludes Telangana.')
fig,ax=chart('Distance changes the five-year ownership case','Bengaluru Chetak versus Activa, partial cash savings in INR without a purchase grant')
sel=tco[tco.grant_inr.eq(0)&tco.years.eq(5)]
bars=ax.barh([f'{k:,} km/year' for k in sel.annual_km],sel.ev_saving_inr,color=[navy,teal,teal],height=.52)
ax.bar_label(bars,labels=[f'{x:,.0f}' for x in sel.ev_saving_inr],padding=7,color=navy)
ax.set_xlim(0,sel.ev_saving_inr.max()*1.2)
ax.set_xticks([])
finish(fig,'04_ownership','Phase V model   /   Equal upkeep. Excludes resale, battery work, interest, renewal insurance, setup and downtime.')
print(f'{len(audit)} checks passed | {len(results)} CSVs | 4 charts | SQLite database')
print(results['focus_states'][['name','e2w','gain_units','growth_pct','penetration_pct','rank_base']].round(2).to_string(index=False))
print('Outputs:',out)

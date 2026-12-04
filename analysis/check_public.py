"""Verify arithmetic and internal consistency of released aggregate outputs, not raw-data reproduction."""
import csv, math
from pathlib import Path
from scipy.stats import f, chi2
from statsmodels.stats.multitest import multipletests
D=Path(__file__).resolve().parents[1]/'data'
def read(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig') as h: return list(csv.DictReader(h))
def near(a,b): assert math.isclose(float(a),float(b),rel_tol=1e-7,abs_tol=1e-9),(a,b)
w=read('participation_weekly'); totals={}
for group in ['gamified','comparison']:
    for kind in ['topic','individual_activity']:
        q=[r for r in w if r['group']==group and r['item_type']==kind]
        a,b=sum(int(r['sum']) for r in q),sum(int(r['count']) for r in q); totals[group,kind]=(a,b)
        for r in q: near(r['mean'],int(r['sum'])/int(r['count']))
assert list(totals.values())==[(406,572),(119,208),(238,605),(87,220)]
for mode in ['legacy','strict','relaxed']:
    m={r['model']:r for r in read('primary_models') if r['sample']==mode}
    a=m['achievement_ANCOVA']; j=m['incremental_engagement_joint']; mot=m['motivation_ANCOVA']
    near(float(a['adjusted_G'])-float(a['adjusted_C']),a['B']); near(float(mot['adjusted_G'])-float(mot['adjusted_C']),mot['B'])
    near(float(j['R2'])-float(a['R2']),j['delta_R2']); near(f.sf(float(j['F']),float(j['df_num']),float(j['df'])),j['p'])
    for key,df in [('GEE_condition_week',3),('GEE_condition_type',1)]: near(chi2.sf(float(m[key]['Wald']),df),m[key]['p'])
    keys=['GEE_condition_week','GEE_condition_type','achievement_ANCOVA','incremental_engagement_joint']; adjusted=multipletests([float(m[k]['p']) for k in keys],method='holm')[1]
    for k,v in zip(keys,adjusted): near(v,m[k]['holm_p'])
q=read('qualitative_Q6_Q8_counts'); assert sum(int(x['learning_nonaffirmative'])+int(x['learning_affirmative']) for x in q)==18
assert sum(int(x['learning_affirmative']) for x in q)==10
assert sum(int(x['learning_nonaffirmative'])+int(x['learning_affirmative']) for x in q if x['points_affirmative']=='1')==14
print('PASS: participation counts, adjusted contrasts, R-squared increments, F and Wald p-values, Holm adjustment, qualitative counts.')

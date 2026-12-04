"""Recompute the reported models from the participant-level analytical inputs (not included in the repository).
Never commit input files or generated individual-level data to a public repository.
Source-linkage and consent checks are outside the scope of this script.
"""
import argparse
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm, statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
p=argparse.ArgumentParser(__doc__)
p.add_argument('--students',required=True,type=Path)
p.add_argument('--participation',required=True,type=Path)
p.add_argument('--alternate',type=Path,help='Optional alternative long participation dataset with the same schema')
p.add_argument('--out',required=True,type=Path)
args=p.parse_args(); O=args.out; O.mkdir(parents=True,exist_ok=True)
r=pd.read_csv(args.students); l=pd.read_csv(args.participation)
assert len(r)==107 and r.id.is_unique and len(l)==1605 and l.id.nunique()==107
assert set(r.id)==set(l.id) and l.groupby('id').size().eq(15).all()
assert not l.duplicated(['id','item']).any() and l.participation.isin([0,1]).all()
assert l.participation.sum()==850
for tag,n in [('A',77),('M',80),('J',69)]: assert r[tag+'_strict'].sum()==n
itemcols={label:[f'{label}_{stem}{i}' for i in range(1,k+1)] for label,stem,k in [('Bpre','B_PRE',40),('Bpost','B_POST',40),('Mpre','M_PRE',29),('Mpost','M_POST',29)]}
def alpha(x):
    x=np.asarray(x,float);return x.shape[1]/(x.shape[1]-1)*(1-np.var(x,axis=0,ddof=1).sum()/np.var(x.sum(axis=1),ddof=1))
def sig(v):return tuple(np.round(np.nan_to_num(np.asarray(v,float),nan=-999999),8))
def fit(form,data):return smf.ols(form,data).fit(cov_type='HC3',use_t=True)
def est(z,term='G'):
    lo,hi=z.conf_int().loc[term];return dict(B=float(z.params[term]),SE=float(z.bse[term]),CI_low=float(lo),CI_high=float(hi),p=float(z.pvalues[term]),t=float(z.tvalues[term]),df=float(z.df_resid),R2=float(z.rsquared),adjusted_R2=float(z.rsquared_adj))
def outcome_means(z,df,y,x):
    return z.predict(pd.DataFrame({'G':[0,1],x:[df[x].mean()]*2})).tolist()
def write_csv(name,df):df.to_csv(O/name,index=False,encoding='utf-8',float_format='%.10g')
# Class-level results on full participation and all three matched samples.
classes=[];descs=[]; reliabilities=[]; primary=[]; modelcoefs=[]; sensitivity=[]; items=[]; leaveclass=[]; eiv=[]; subgroup=[]; selection=[]; bsub=[]
gee=smf.gee('participation ~ G*C(week) + G*C(item_type)','id',l,family=sm.families.Binomial(),cov_struct=sm.cov_struct.Exchangeable()).fit();wt=gee.wald_test_terms(scalar=True).table;pg=[float(wt.loc['G:C(week)','pvalue']),float(wt.loc['G:C(item_type)','pvalue'])];
gee_ci=gee.conf_int().loc['G:C(item_type)[T.topic]']; print('GEE',gee.params.to_dict(),pg,'working corr',gee.cov_struct.dep_params);write_csv('gee_primary_coefficients.csv',pd.DataFrame({'term':gee.params.index,'B':gee.params.values,'SE':gee.bse.values,'p':gee.pvalues.values,'CI_low':gee.conf_int().iloc[:,0].values,'CI_high':gee.conf_int().iloc[:,1].values}));write_csv('participation_weekly.csv',l.groupby(['group','week','item_type']).participation.agg(['sum','count','mean']).reset_index());
# Sensitivity using same roster matched Sayfa1 records (absence-as-zero assumption; not equivalent source verification).
alt = None
if args.alternate:
    alt = pd.read_csv(args.alternate)
    assert len(alt)==1605 and alt.id.nunique()==107
for name,data in [('primary',l),('nonzero',l[l.id.isin(r.loc[~r.zero_participation,'id'])])]+([('alternate_matched_Sayfa1',alt)] if alt is not None else []):
    for corr in ['exchangeable','independence']:
        g=smf.gee('participation ~ G*C(week) + G*C(item_type)','id',data,family=sm.families.Binomial(),cov_struct=sm.cov_struct.Exchangeable() if corr=='exchangeable' else sm.cov_struct.Independence()).fit();w=g.wald_test_terms(scalar=True).table;term='G:C(item_type)[T.topic]';sensitivity.append({'sample':name,'model':f'GEE_{corr}','n':data.id.nunique(),'B':g.params[term],'SE':g.bse[term],'CI_low':g.conf_int().loc[term,0],'CI_high':g.conf_int().loc[term,1],'p':g.pvalues[term],'week_p':float(w.loc['G:C(week)','pvalue'])})
# EIV conditional sensitivity: lambda assumed pooled-within-condition reliability (not KR20 itself).
# A class-stratified student bootstrap, conditional on the four observed classes, fixed lambda.
# Alternative assumption uses pooled reliability and an additive common error variance.
def eiv_calc(x,y,g,rel,scheme):
    m0=x[g==0].mean();m1=x[g==1].mean();dy=y[g==1].mean()-y[g==0].mean();dx=m1-m0
    xc=x-np.where(g==1,m1,m0);yc=y-np.where(g==1,y[g==1].mean(),y[g==0].mean());sxx=xc@xc;sxy=xc@yc
    if scheme=='within': den=sxx*rel
    else: den=sxx-(len(x)-2)*(1-rel)*np.var(x,ddof=1)
    if den<=0:return (np.nan,np.nan)
    b=sxy/den;return dy-b*dx,b
rng=np.random.default_rng(20261203)
for mode in ['legacy','strict','relaxed']:
    a=r[r['A_'+mode]].copy();m=r[r['M_'+mode]].copy();j=r[r['J_'+mode]].copy();a['gain']=a.achievement_post-a.achievement_pre
    for group,sub in a.groupby('group'):
        descs.append({'sample':mode,'outcome':'achievement','group':group,'n':len(sub),'pre_mean':sub.achievement_pre.mean(),'pre_sd':sub.achievement_pre.std(),'post_mean':sub.achievement_post.mean(),'post_sd':sub.achievement_post.std(),'gain_mean':sub.gain.mean(),'gain_sd':sub.gain.std(),'CAR':sub.CAR.mean(),'IAPR':sub.IAPR.mean(),'overall':sub.participation_rate.mean()})
    for group,sub in m.groupby('group'):
        descs.append({'sample':mode,'outcome':'motivation','group':group,'n':len(sub),'pre_mean':sub.motivation_pre.mean(),'pre_sd':sub.motivation_pre.std(),'post_mean':sub.motivation_post.mean(),'post_sd':sub.motivation_post.std()})
    for sec,full in r.groupby('section'):
        sa=a[a.section.eq(sec)];smot=m[m.section.eq(sec)];classes.append({'sample':mode,'section':sec,'group':full.group.iloc[0],'n_behaviour':len(full),'CAR_all':full.CAR.mean(),'IAPR_all':full.IAPR.mean(),'overall_all':full.participation_rate.mean(),'n_achievement':len(sa),'CAR_matched':sa.CAR.mean(),'IAPR_matched':sa.IAPR.mean(),'overall_matched':sa.participation_rate.mean(),'pre_mean':sa.achievement_pre.mean(),'pre_sd':sa.achievement_pre.std(),'post_mean':sa.achievement_post.mean(),'post_sd':sa.achievement_post.std(),'gain_mean':sa.gain.mean(),'gain_sd':sa.gain.std(),'n_motivation':len(smot),'motivation_pre':smot.motivation_pre.mean(),'motivation_post':smot.motivation_post.mean()})
    for label,df in [('Bpre',a),('Bpost',a),('Mpre',m),('Mpost',m)]:
        v=df[itemcols[label]].to_numpy(float); rel=alpha(v);reliabilities.append({'sample':mode,'measure':label,'n':len(df),'k':v.shape[1],'alpha_KR20':rel})
        if label.startswith('M'):
            for sub,ii in [('self_efficacy',(0,4)),('value',(4,9)),('active_strategies',(9,17)),('environment',(17,23)),('goal_orientation',(23,29))]:
                reliabilities.append({'sample':mode,'measure':label+'_'+sub,'n':len(df),'k':ii[1]-ii[0],'alpha_KR20':alpha(v[:,ii[0]:ii[1]])})
        if label.startswith('B'):
            for k in range(v.shape[1]):
                rest=v.sum(axis=1)-v[:,k];corr=np.corrcoef(v[:,k],rest)[0,1] if np.std(v[:,k]) and np.std(rest) else np.nan;items.append({'sample':mode,'measure':label,'item':k+1,'n':len(df),'proportion_correct':v[:,k].mean(),'corrected_item_total':corr,'alpha_if_deleted':alpha(np.delete(v,k,axis=1)),'gamified_p':v[df.G.to_numpy()==1,k].mean(),'comparison_p':v[df.G.to_numpy()==0,k].mean()})
    za=fit('achievement_post ~ G + achievement_pre',a);zb=fit('achievement_post ~ G + achievement_pre + CAR + IAPR',a);zm=fit('motivation_post ~ G + motivation_pre',m);joint=zb.f_test('CAR=0,IAPR=0');ct=zb.t_test('CAR=IAPR');pvals=pg+[float(za.pvalues.G),float(joint.pvalue)];adj=multipletests(pvals,method='holm')[1];
    for nam,z,df,y,x in [('achievement_ANCOVA',za,a,'achievement_post','achievement_pre'),('engagement_regression',zb,a,'achievement_post','achievement_pre'),('motivation_ANCOVA',zm,m,'motivation_post','motivation_pre')]:
        for term in z.params.index:modelcoefs.append({'sample':mode,'model':nam,'n':len(df),'term':term,**est(z,term)})
        if nam!='engagement_regression':
            cm,gm=outcome_means(z,df,y,x);primary.append({'sample':mode,'model':nam,'n':len(df),'n_G':int(df.G.sum()),'n_C':int((df.G==0).sum()),'adjusted_G':gm,'adjusted_C':cm,**est(z),'holm_p':adj[2] if nam=='achievement_ANCOVA' else np.nan})
    primary.append({'sample':mode,'model':'incremental_engagement_joint','n':len(a),'n_G':int(a.G.sum()),'n_C':int((a.G==0).sum()),'B':np.nan,'p':float(joint.pvalue),'holm_p':adj[3],'F':float(joint.fvalue),'df':float(joint.df_denom),'df_num':float(joint.df_num),'delta_R2':zb.rsquared-za.rsquared,'R2':zb.rsquared,'corr_CAR_IAPR':a.CAR.corr(a.IAPR),'contrast_B':float(ct.effect.item()),'contrast_CI_low':float(ct.conf_int()[0,0]),'contrast_CI_high':float(ct.conf_int()[0,1]),'contrast_p':float(ct.pvalue)})
    primary.append({'sample':mode,'model':'GEE_condition_week','n':107,'p':pg[0],'holm_p':adj[0],'Wald':float(wt.loc['G:C(week)','statistic'])});primary.append({'sample':mode,'model':'GEE_condition_type','n':107,'p':pg[1],'holm_p':adj[1],'Wald':float(wt.loc['G:C(item_type)','statistic']),'B':float(gee.params['G:C(item_type)[T.topic]']),'SE':float(gee.bse['G:C(item_type)[T.topic]']),'CI_low':float(gee_ci.iloc[0]),'CI_high':float(gee_ci.iloc[1])})
    zg=fit('gain ~ G',a);sensitivity.append({'sample':mode,'model':'gain_HC3','n':len(a),**est(zg)})
    zp=fit('achievement_post ~ G',a);sensitivity.append({'sample':mode,'model':'unadjusted_post_HC3','n':len(a),**est(zp)})
    for nam,df in [('common',j),('nonzero',a[~a.zero_participation])]:
        z=fit('achievement_post ~ G + achievement_pre',df);sensitivity.append({'sample':mode,'model':nam+'_ANCOVA','n':len(df),**est(z)})
        z=fit('achievement_post ~ G + achievement_pre + CAR + IAPR',df);sensitivity.append({'sample':mode,'model':nam+'_engagement_joint','n':len(df),'B':z.params.G,'p':float(z.f_test('CAR=0,IAPR=0').pvalue),'F':float(z.f_test('CAR=0,IAPR=0').fvalue)})
    loo=[fit('achievement_post ~ G + achievement_pre',a.drop(index=i)).params.G for i in a.index];sensitivity.append({'sample':mode,'model':'leave_one_student_out_range','n':len(a),'B':za.params.G,'range_low':min(loo),'range_high':max(loo)})
    for tag,df,y,x in [('achievement',a,'achievement_post','achievement_pre'),('motivation',m,'motivation_post','motivation_pre')]:
        z=fit(f'{y} ~ G*{x}',df);sensitivity.append({'sample':mode,'model':tag+'_slope_interaction','n':len(df),**est(z,'G:'+x)})
    for term in ['CAR','IAPR']:
        z=fit(f'achievement_post ~ G + achievement_pre + {term}',a);sensitivity.append({'sample':mode,'model':'separate_'+term,'n':len(a),**est(z,term)})
    for sec in sorted(a.section.unique()):
        z=fit('achievement_post ~ G + achievement_pre',a[a.section.ne(sec)]);leaveclass.append({'sample':mode,'excluded_section':sec,'n':int(z.nobs),'B':z.params.G,'note':'Descriptive influence check only; no class-level inference.'})
    for group,gg in r.groupby('group'):
        for in_a,ss in gg.groupby('A_'+mode):selection.append({'sample':mode,'group':group,'matched_achievement':bool(in_a),'n':len(ss),'CAR':ss.CAR.mean(),'IAPR':ss.IAPR.mean(),'overall':ss.participation_rate.mean(),'pre_available_n':ss.achievement_pre.notna().sum(),'pre_mean_available':ss.achievement_pre.mean()})
    # pooled diagnostic pre reliability is merely an anchor; lambda grid fixed before inspecting corrected effects
    rho=alpha(a[itemcols['Bpre']]); rel_grid=sorted(set([.60,.70,.713,.80,.90,1.0,round(rho,6)]));x=a.achievement_pre.to_numpy();y=a.achievement_post.to_numpy();g=a.G.to_numpy();sections=a.section.to_numpy(); strata=[np.flatnonzero(sections==c) for c in np.unique(sections)];inds=np.concatenate([rng.choice(st,size=(10000,len(st)),replace=True) for st in strata],axis=1);xb=x[inds];yb=y[inds];gb=g[inds];n1=gb.sum(axis=1);n0=gb.shape[1]-n1;mx1=(xb*gb).sum(axis=1)/n1;mx0=(xb*(1-gb)).sum(axis=1)/n0;my1=(yb*gb).sum(axis=1)/n1;my0=(yb*(1-gb)).sum(axis=1)/n0;xc=xb-np.where(gb==1,mx1[:,None],mx0[:,None]);yc=yb-np.where(gb==1,my1[:,None],my0[:,None]);sxx=(xc*xc).sum(axis=1);sxy=(xc*yc).sum(axis=1);dx=mx1-mx0;dy=my1-my0
    for scheme in ['within','pooled']:
        for rel in rel_grid:
            b,slope=eiv_calc(x,y,g,rel,scheme);den=sxx*rel if scheme=='within' else sxx-(len(x)-2)*(1-rel)*np.var(xb,axis=1,ddof=1);valid=den>0; bv=dy[valid]-sxy[valid]/den[valid]*dx[valid];lo,hi=np.quantile(bv,[.025,.975]);eiv.append({'sample':mode,'scheme':scheme,'n':len(a),'assumed_reliability':rel,'B_condition':b,'corrected_baseline_slope':slope,'bootstrap_CI_low':lo,'bootstrap_CI_high':hi,'bootstrap_valid':int(valid.sum()),'bootstrap_n':10000,'interpretation':'Fixed-reliability assumption; conditional student bootstrap stratified by observed class; not class-robust.'})
# Evaluate fixed legacy negative-item rule and sample-specific pooled negative diagnostics; preserve all 40 items as primary.
it=pd.DataFrame(items); fixed=it[(it['sample']=='legacy')&(it.measure=='Bpost')&(it.corrected_item_total<0)].item.tolist(); print('legacy negative post',fixed)
for mode in ['legacy','strict','relaxed']:
    a=r[r['A_'+mode]].copy(); sample_neg=it[(it['sample']==mode)&(it.measure=='Bpost')&(it.corrected_item_total<0)].item.tolist();pre_neg=it[(it['sample']==mode)&(it.measure=='Bpre')&(it.corrected_item_total<0)].item.tolist()
    for lab,neg in [('fixed_legacy_negative_items',fixed),('sample_specific_negative_items',sample_neg)]:
        keep=[c for i,c in enumerate(itemcols['Bpost'],1) if i not in neg];a['post_reduced']=a[keep].mean(axis=1)*100;z=fit('post_reduced ~ G + achievement_pre',a);cm,gm=outcome_means(z,a,'post_reduced','achievement_pre');bsub.append({'sample':mode,'rule':lab,'n':len(a),'deleted_items':','.join(map(str,neg)),'k':len(keep),'KR20':alpha(a[keep]),'adjusted_G':gm,'adjusted_C':cm,**est(z)})
    # Fixed original scoring and no item deletion primary; record negative pre items and alternative excluding them only as exploration.
    print(mode,'negative pre',pre_neg,'negative post',sample_neg)
# Check alternate positive-only version after mapping, zero imputation only an explicitly conditional exploratory test.
if alt is not None:
    aw=alt.groupby(['id','item_type']).participation.mean().unstack().rename(columns={'topic':'CAR_alt','individual_activity':'IAPR_alt'}); aa=r[r.A_strict].merge(aw,left_on='id',right_index=True);z=fit('achievement_post ~ G + achievement_pre + CAR_alt + IAPR_alt',aa);sensitivity.append({'sample':'strict','model':'alternate_matched_Sayfa1_engagement_joint','n':len(aa),'B':z.params.G,'p':float(z.f_test('CAR_alt=0,IAPR_alt=0').pvalue),'F':float(z.f_test('CAR_alt=0,IAPR_alt=0').fvalue)})
for file,records in [('descriptives.csv',descs),('class_descriptives.csv',classes),('reliability.csv',reliabilities),('primary_models.csv',primary),('model_coefficients.csv',modelcoefs),('sensitivity.csv',sensitivity),('item_diagnostics.csv',items),('leave_one_class_out.csv',leaveclass),('measurement_error_sensitivity.csv',eiv),('posttest_item_sensitivity.csv',bsub),('sample_selection_descriptives.csv',selection)]:write_csv(file,pd.DataFrame(records))

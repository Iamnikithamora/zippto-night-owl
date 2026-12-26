import pandas as pd, numpy as np, statsmodels.formula.api as smf
o = pd.read_parquet('data/orders_clean.parquet')
e = pd.read_csv('data/raw/experiment_assignment.csv').set_index('customer_id')
night_users = set(o[o.since_launch & o.is_night].customer_id)
day = o[~o.is_night].groupby(['customer_id','since_launch']).size().unstack(fill_value=0).reindex(e.index, fill_value=0)
day['night_user']=day.index.isin(night_users)
t=day.groupby('night_user').mean(); t.columns=['day_orders_pre','day_orders_post']; t['change']=t.day_orders_post-t.day_orders_pre
print(t.round(3)); t.to_csv('data/night_users_day.csv')
day['chg']=day[True]-day[False]; a,b=day[day.night_user].chg,day[~day.night_user].chg
d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); print('DiD',d,d-1.96*se,d+1.96*se)
# robustness of experiment to tenure imbalance
u=e.copy(); c=pd.read_csv('data/raw/customers.csv').set_index('customer_id')
u['tenure']=(pd.Timestamp('2026-09-28')-pd.to_datetime(c.signup_date)).dt.days; u['city']=c.city
u['pre']=o[~o.since_launch].groupby('customer_id').size(); u['night']=o[o.since_launch&o.is_night].groupby('customer_id').size(); u=u.fillna({'pre':0,'night':0})
m=smf.ols('night ~ C(experiment_group) + tenure + pre + C(city)',u).fit(cov_type='HC1'); print('adjusted effect',m.params.iloc[1],m.conf_int().iloc[1].tolist())
# 4-week night demand forecast: city level x weekday factor
n=o[o.since_launch&o.is_night].groupby(['date','city']).size().unstack(); n.index=pd.to_datetime(n.index)
def fc(train, idx, window=28):
    last=train.tail(window); dow=last.groupby(last.index.dayofweek).mean()/last.mean()
    return pd.DataFrame(dow.loc[idx.dayofweek].values*last.mean().values, index=idx, columns=train.columns)
errs=[]
for cut in ['2026-10-26','2026-11-09']:
    tr=n[n.index<cut]; te=n[(n.index>=cut)&(n.index<pd.Timestamp(cut)+pd.Timedelta('14D'))]
    p=fc(tr,te.index); errs.append(((p-te).abs().sum().sum()/te.sum().sum(), (p-te).values))
    print(cut,'WAPE',errs[-1][0])
resid=np.concatenate([x[1] for x in errs])
f=fc(n,pd.date_range(n.index.max()+pd.Timedelta('1D'),periods=28))
lo=np.percentile(resid,10,axis=0); hi=np.percentile(resid,90,axis=0)
rows=[(d.date(),c,f.loc[d,c],max(f.loc[d,c]+lo[i],0),f.loc[d,c]+hi[i]) for d in f.index for i,c in enumerate(f.columns)]
r=pd.DataFrame(rows,columns=['date','city','forecast','lo80','hi80']); r.to_csv('data/forecast.csv',index=False)
r['week']=(pd.to_datetime(r.date)-f.index[0]).dt.days//7+1
w=r.groupby(['week','city']).forecast.sum().unstack().round(); print(w)

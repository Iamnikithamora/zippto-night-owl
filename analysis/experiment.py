"""Experiment readout. User-level, intention-to-treat. Run after build.py."""
import pandas as pd, numpy as np, duckdb
from scipy import stats
rng = np.random.default_rng(42)
o = pd.read_parquet('data/orders_clean.parquet')
e = pd.read_csv('data/raw/experiment_assignment.csv')
c = pd.read_csv('data/raw/customers.csv')
u = e.merge(c, on='customer_id')
o['var_margin'] = o.net_revenue - o.rider_cost - o.packaging_cost
def add(mask, col, val=None):
    s = o[mask].groupby('customer_id')
    u[col] = u.customer_id.map(s.size() if val is None else s[val].sum()).fillna(0)
pre, post = ~o.since_launch, o.since_launch
night, day = post & o.is_night, post & ~o.is_night
add(pre,'pre_orders'); add(pre,'pre_gmv','gmv'); add(night,'night_orders'); add(day,'day_orders'); add(post,'all_orders')
add(night,'night_margin','var_margin'); add(day,'day_margin','var_margin'); add(post,'total_margin','var_margin')
u['converted'] = (u.night_orders>0).astype(int)
T, C = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']

print('== randomisation')
print('n', len(C), len(T), 'SRM p', stats.chisquare([len(C),len(T)]).pvalue)
ct = pd.crosstab(u.city, u.experiment_group); print(ct, 'city p', stats.chi2_contingency(ct).pvalue)
u['tenure'] = (pd.Timestamp('2026-09-28') - pd.to_datetime(u.signup_date)).dt.days
T, C = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']
bal=[]
for m in ['pre_orders','pre_gmv','tenure']:
    t,cc=T[m],C[m]; smd=(t.mean()-cc.mean())/np.sqrt((t.var()+cc.var())/2)
    bal.append((m,cc.mean(),t.mean(),smd,stats.ttest_ind(t,cc,equal_var=False).pvalue))
bal=pd.DataFrame(bal,columns=['metric','control','free','std_diff','p']); print(bal.to_string(index=False))

def diff(t,cc):
    d=t.mean()-cc.mean(); se=np.sqrt(t.var()/len(t)+cc.var()/len(cc))
    return cc.mean(), t.mean(), d, d-1.96*se, d+1.96*se, 2*stats.norm.sf(abs(d/se))
rows=[]
for label,m in [('Night conversion (share of users)','converted'),('Night orders per user','night_orders'),('Day orders per user','day_orders'),
  ('All orders per user','all_orders'),('Night variable margin per user (Rs)','night_margin'),('Day variable margin per user (Rs)','day_margin'),('Total variable margin per user (Rs)','total_margin')]:
    cm,tm,d,lo,hi,p = diff(T[m],C[m])
    # CUPED with pre-launch orders
    th=np.cov(u[m],u.pre_orders)[0,1]/u.pre_orders.var(); adj=u[m]-th*(u.pre_orders-u.pre_orders.mean())
    _,_,d2,lo2,hi2,p2 = diff(adj[T.index],adj[C.index])
    rows.append((label,cm,tm,d,lo,hi,100*d/cm,p,d2,lo2,hi2))
# per-order metrics, clustered by customer (ratio estimator, delta method)
def ratio(g,num,den):
    x,y=g[num],g[den]; r=x.sum()/y.sum(); return r, (x-r*y).var()/(len(g)*y.mean()**2)
add(night,'night_gmv','gmv')
T, C = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']
for label,num in [('Night AOV (Rs)','night_gmv'),('Night variable margin per order (Rs)','night_margin')]:
    rc,vc=ratio(C,num,'night_orders'); rt,vt=ratio(T,num,'night_orders'); d=rt-rc; se=np.sqrt(vc+vt)
    rows.append((label,rc,rt,d,d-1.96*se,d+1.96*se,100*d/rc,2*stats.norm.sf(abs(d/se)),np.nan,np.nan,np.nan))
res=pd.DataFrame(rows,columns=['metric','control','free','diff','ci_lo','ci_hi','lift_pct','p','cuped_diff','cuped_lo','cuped_hi'])
print(res.round(4).to_string(index=False)); res.to_csv('data/experiment_results.csv',index=False); bal.to_csv('data/balance.csv',index=False)

# bootstrap CI for relative lift
a,b=T.night_orders.values,C.night_orders.values
boot=[rng.choice(a,len(a)).mean()/rng.choice(b,len(b)).mean()-1 for _ in range(2000)]
print('lift CI', np.percentile(boot,[2.5,97.5]))

print('== novelty (weekly night orders per assigned user)')
w=o[night].groupby(['week_no','experiment_group']).size().unstack()
w['control']/=len(C); w['free_delivery']/=len(T); w['lift_pct']=100*(w.free_delivery/w.control-1)
# per-week SE of the lift from user-level counts
los,his=[],[]
for wk in w.index:
    s=o[night&(o.week_no==wk)].groupby('customer_id').size()
    x=u.customer_id.map(s).fillna(0); t,cc=x[T.index],x[C.index]
    se=np.sqrt(t.var()/len(t)/cc.mean()**2 + t.mean()**2*cc.var()/len(cc)/cc.mean()**4)
    l=t.mean()/cc.mean()-1; los.append(100*(l-1.96*se)); his.append(100*(l+1.96*se))
w['lo'],w['hi']=los,his
print(w.round(4).to_string()); w.to_csv('data/weekly_lift.csv')
reg=stats.linregress(w.index,w.lift_pct); print('lift slope pts/week',reg.slope,'+-',1.96*reg.stderr,'p',reg.pvalue)

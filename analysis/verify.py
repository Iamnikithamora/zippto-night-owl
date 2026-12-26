"""Independent pandas re-computation of the 12 answers from raw CSVs (does not use the SQL)."""
import pandas as pd, numpy as np
o = pd.read_csv('data/raw/orders.csv')
utc = o.created_at.str.endswith('Z')
o['ts'] = pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z')) + pd.to_timedelta(np.where(utc,330,0),unit='m')
cm = dict(mumbai='Mumbai',bombay='Mumbai',bengaluru='Bengaluru',bangalore='Bengaluru',blr='Bengaluru',gurugram='Gurugram',gurgaon='Gurugram',hyderabad='Hyderabad',hyd='Hyderabad')
o['city'] = o.city.str.strip().str.lower().map(cm)
u = o.drop_duplicates('order_id'); u = u[~u.is_test]
r = u[u.status=='REFUNDED']; ref = -r.groupby(r.order_id.str[:-2]).gmv.sum()
d = u[u.status=='DELIVERED'].copy(); d['ref'] = d.order_id.map(ref).fillna(0)
d['night'] = d.ts.dt.hour<4; p = d[d.ts>='2026-09-28'].copy()
rider = pd.read_csv('data/raw/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
p['vm'] = .22*(p.gmv-p.discount)+p.delivery_fee-p.ts.dt.hour.map(rider)-7
n = p[p.night]; stores = pd.read_csv('data/raw/stores.csv'); ns = stores[stores.night_enabled]
print(1,len(d)); g=p.groupby('city'); print(2,(g.gmv.sum()-g.ref.sum()).sort_values(ascending=False).round(2).to_dict())
print(3,round(100*p.night.mean(),2)); print(4,p.groupby('night').gmv.mean().round(2).to_dict())
print(5,(p.delivered_minutes<=p.promised_minutes).groupby(p.night).mean().mul(100).round(2).to_dict())
print(6,round(p[~p.night].vm.mean(),2), round((n.vm.sum()-2300*len(ns)*56)/len(n),2))
print(7,((n.groupby('city').vm.sum()-2300*56*ns.groupby('city').size())/n.groupby('city').size()).round(2).to_dict())
k=n.customer_id.value_counts(); print(8,round(100*(k>=2).mean(),2))
s=p.groupby('night')[['ref','gmv']].sum(); print(9,(100*s.ref/s.gmv).round(3).to_dict())
print(10,len(o)-o.order_id.nunique()); print(11,int(utc.sum()))
e=pd.read_csv('data/raw/experiment_assignment.csv'); x=n.customer_id.value_counts()
m=e.customer_id.map(x).fillna(0).groupby(e.experiment_group).mean(); print(12,m.round(4).to_dict(),round(100*(m['free_delivery']/m['control']-1),2))

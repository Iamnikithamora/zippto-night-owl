"""Night P&L scenarios (model, not measured). Per 8 weeks, using control-arm behaviour when the fee is Rs 25."""
import pandas as pd, numpy as np
o = pd.read_parquet('data/orders_clean.parquet'); o['vm']=o.net_revenue-o.rider_cost-o.packaging_cost
n = o[o.since_launch & o.is_night]
e = pd.read_csv('data/raw/experiment_assignment.csv')
vm_c = n[n.experiment_group=='control'].vm.mean()
scale = (n.experiment_group=='control').sum()/(e.experiment_group=='control').sum()*len(e)/len(n)
orders = n.groupby('city').size()
ref = n.refunded.mean()   # average refunded Rs per night order (all night orders)
def pnl(vm, sc, stores, keep=1.0, refunds=False):
    total=0
    for c,k in stores.items():
        if k==0: continue
        r = keep if k<4 else 1.0
        total += orders[c]*sc*r*(vm - (ref if refunds else 0)) - 2300*56*k
    return total
four = dict.fromkeys(orders.index,4)
two = {**four,'Gurugram':2,'Hyderabad':2}
rec = {'Bengaluru':3,'Mumbai':3,'Gurugram':0,'Hyderabad':0}
plans=[('A. Today: 16 stores, half free',n.vm.mean(),1,four,1),
 ('B. Rs 25 fee for all, 16 stores',vm_c,scale,four,1),
 ('C. Fee + 2 stores each in Gurugram/Hyderabad',vm_c,scale,two,1),
 ('D. Fee, night only in Bengaluru and Mumbai (4 stores each)',vm_c,scale,{**rec,'Bengaluru':4,'Mumbai':4},1),
 ('E. Recommended: fee, Bengaluru and Mumbai on 3 stores each, all demand kept',vm_c,scale,rec,1),
 ('E2. Same, only 90% of demand kept',vm_c,scale,rec,.9),
 ('F. Stop night delivery',0,0,dict.fromkeys(orders.index,0),1)]
s=pd.DataFrame([(name,pnl(v,sc,st,k),pnl(v,sc,st,k,True)) for name,v,sc,st,k in plans],
  columns=['scenario','cost_sheet_basis_8wk','after_refunds_8wk'])
for c in ['cost_sheet_basis','after_refunds']: s[c+'_lakh_per_year']=s[c+'_8wk']*365/56/1e5
s.to_csv('data/scenarios.csv',index=False); print(s.round(2).to_string(index=False)); print('control vm',vm_c,'refund/order',ref,'breakeven',2300/vm_c,2300/(vm_c-ref),'scale',scale)
for c in ['Bengaluru','Mumbai','Gurugram','Hyderabad']: print(c, orders[c]*scale/56/3, orders[c]*scale/56/2)

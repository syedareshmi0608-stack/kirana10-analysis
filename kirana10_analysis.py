"""Kirana10 Round 1 - reproduces every Part A answer from the raw CSVs.
Usage: put the six CSVs next to this file (or set KIRANA_DATA=/path/) and run: python kirana10_analysis.py
Requires: pandas, numpy"""
import os
import pandas as pd, numpy as np
U=os.environ.get('KIRANA_DATA','./')
if not U.endswith('/'): U+='/'
def load():
    o=pd.read_csv(U+'orders.csv');c=pd.read_csv(U+'customers.csv');r=pd.read_csv(U+'refunds.csv')
    raw=o.copy()
    o=o.drop_duplicates().copy()
    o['ts']=pd.to_datetime(o.order_ts_utc,utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    # POS migration: Pune stores bill in paise from 15-Sep-2026 (IST)
    paise=o.store_id.isin(['P01','P02','P03'])&(o.gmv/o['items']>1000)
    o.loc[paise,['gmv','discount','delivery_fee']]/=100
    o['paise']=paise
    o=o[~o.customer_id.str.startswith('QA')&(o.store_id!='S000')].copy()
    o['month']=o.ts.dt.month
    ref=r.groupby('order_id').amount_inr.sum()
    o['refund']=o.order_id.map(ref).fillna(0)
    d=o[o.status=='delivered'].copy()
    d['net']=d.gmv-d.discount+d.delivery_fee
    d['cogs']=.76*d.gmv
    d['rider']=32+1.5*d.delivered_minutes
    d['pack']=6.0
    d['pg']=np.where(d.payment_method!='COD',.018*d.net,0)
    d['cm']=d.net-d.cogs-d.rider-d.pack-d.pg-d.refund
    d['late']=d.delivered_minutes>d.promised_minutes+5
    c['signup']=pd.to_datetime(c.signup_ts_utc,utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    return raw,o,d,c,r

RING_MIN=3   # flagged rider + refunded order >=3 times (no account has 3-8, the ring starts at 9)
raw,o,d,c,r=load()
ms=pd.read_csv(U+'marketing_spend.csv');a=pd.read_csv(U+'app_sessions_daily.csv')
print('A1',len(d))
print('A2',round(d[d.month==10].net.sum()))
print('A3',{m:round(d[d.month==m].cm.mean(),2) for m in (9,11)})
s=d.sort_values('ts').copy();s['k']=s.groupby('customer_id').cumcount()
f=s[s.k==0].set_index('customer_id');n=s[s.k==1].set_index('customer_id').ts
f['rep']=((n.reindex(f.index)-f.ts)<=pd.Timedelta(hours=720))
f['signup']=c.set_index('customer_id').signup.reindex(f.index)
f=f[f.signup>='2026-04-01']
j=f[f.month==7];print('A4',len(j),round(j.rep.mean()*100,2))
k=f[f.month.between(4,8)];x=k.groupby('late').rep.agg(['mean','size']);print('A5 late/ontime\n',x)
w=d.assign(wk=d.ts.dt.to_period('W').dt.start_time)
sl=w[w.month==11].groupby('store_id').late.mean().sort_values(ascending=False)
st=sl.index[0];wk=w[w.store_id==st].groupby('wk').late.mean()
print('A6',st,round(sl.iloc[0]*100,1),wk[wk>.25].index[0].date())
# A7: riders whose refunded-order share is > 5x the network, then accounts repeatedly refunded on their orders
rr=d.groupby('rider_id').refund.agg(lambda s:(s>0).mean())
riders=sorted(rr[rr>5*(d.refund>0).mean()].index)
hit=d[d.rider_id.isin(riders)&(d.refund>0)].groupby('customer_id').size()
ring=set(hit[hit>=RING_MIN].index)
print('A7',riders,len(ring),round(d[d.customer_id.isin(ring)].refund.sum()),'all statuses',round(o[o.customer_id.isin(ring)].refund.sum()))
x=a[a.date_ist>='2026-09-01'].groupby('app_version')[['sessions','orders_placed']].sum()
print('A8',(x.orders_placed/x.sessions*100).round(3).to_dict())
y=a[a.date_ist>='2026-09-01'].groupby(['city','app_version'])[['sessions','orders_placed']].sum()
cv=(y.orders_placed/y.sessions).unstack();wt=y.sessions.unstack()[5.0]
print(' within-city pp',round(((cv[5.0]-cv[4.9])*wt).sum()/wt.sum()*100,3))
# robustness: only dates on which a city had both versions live
z=a[a.date_ist>='2026-09-01'].pivot_table(index=['city','date_ist'],columns='app_version',values=['sessions','orders_placed']).dropna().groupby('city').sum()
dz=z['orders_placed'][5.0]/z['sessions'][5.0]-z['orders_placed'][4.9]/z['sessions'][4.9]
print(' same-days pp',round((dz*z['sessions'][5.0]).sum()/z['sessions'][5.0].sum()*100,3),(dz*100).round(3).to_dict())
fe=d[d.coupon_code=='FEST50'];ex=set(d[d.ts<'2026-10-01'].customer_id)
print('A9 %',round(fe.customer_id.isin(ex).mean()*100,2))
for lab,ids in [('existing FEST50 users',ex&set(fe.customer_id)),('all existing',ex)]:
    e=d[d.customer_id.isin(ids)];print(lab,round(e[e.month.isin([8,9])].gmv.mean(),2),round(e[e.month.isin([10,11])].gmv.mean(),2))
sp=ms[ms.date_ist.str.startswith('2026-10')].groupby('channel').spend_inr.sum()
q=c[~c.customer_id.str.startswith('QA')&(c.signup.dt.month==10)&(c.signup.dt.year==2026)]
cac=sp/q.acquisition_channel.value_counts().reindex(sp.index);print('A10',cac.round(2).to_dict())

# ---- Margin bridge: September -> November, Rs per delivered order ----
def parts(m):
    x=d[d.month==m]; n=len(x); fest=x.coupon_code.eq('FEST50'); isring=x.customer_id.isin(ring)
    return {'FEST50 discount':-x[fest].discount.sum()/n,'Other coupons':-x[~fest].discount.sum()/n,
            'Basket size (24% of gmv)':.24*x.gmv.sum()/n,'Delivery fee':x.delivery_fee.sum()/n,
            'Payment gateway':-x.pg.sum()/n,'Refunds: ring accounts':-x[isring].refund.sum()/n,
            'Refunds: everyone else':-x[~isring].refund.sum()/n,'Rider payout (slower)':-x.rider.sum()/n,
            'Packaging':-x['pack'].sum()/n}
p9,p11=parts(9),parts(11)
print('Bridge');[print(f'  {k:28s}{p11[k]-p9[k]:8.2f}') for k in p9]
print('  total',round(sum(p11.values())-sum(p9.values()),2))

"""Builds report/Zippto_Night_Owl_Report.pdf. Run from the repo root."""
import pandas as pd, pathlib
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Spacer, Table, PageBreak, Preformatted
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
base='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('D',base+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('DB',base+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='D',boldItalic='DB')
S=getSampleStyleSheet()
for n in ['Normal','Title','Heading1','Heading2','Code']:
    S[n].fontName='D' if n in ('Normal','Code') else 'DB'
S['Normal'].fontSize=8.8; S['Normal'].leading=12; S['Normal'].spaceAfter=4; S['Code'].fontSize=6.5; S['Code'].leading=8; S['Code'].leftIndent=0
story=[]
def h1(t): story.append(P(t,S['Heading1']))
def h(t): story.append(P(t,S['Heading2']))
def p(t): story.append(P(t,S['Normal']))
def tb(rows,w=None):
    data=[[P(f'<b>{c}</b>' if i==0 else str(c),S['Normal']) for c in r] for i,r in enumerate(rows)]
    story.append(Table(data,colWidths=w,repeatRows=1,style=[('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef7')),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.append(Spacer(1,6))

h1('CFO memo: should Zippto keep delivering at night?')
p('<b>Decision.</b> Do not keep night delivery as it runs today. (1) End free night delivery now. (2) Close the night shift in Gurugram and Hyderabad. (3) Run Bengaluru and Mumbai on 3 night stores each as a 6-week trial. Keep it only if it reaches <b>47 orders per store-night</b> and is positive after refunds; otherwise close night delivery.')
p('<b>1. Nights lose money today.</b> ₹−21.52 per night order against ₹+97.17 per day order: ₹6.3 lakh lost in 8 weeks (about ₹41 lakh a year); ₹66 lakh a year once refunds are counted. Each night order does earn ₹48.71 before store cost, but stores average 32.7 orders a night and need 47. Gurugram and Hyderabad average about 23 and lose over ₹50 per order.')
p('<b>2. Free delivery buys orders at a loss.</b> It raised night orders per user by 14.9% (95% CI about 10% to 20%) but cut total margin per user by ₹7.47 (CI ₹1.16 to ₹13.77), before counting any change in refunds. The lift fell from 37% in week 9 to 0% in week 16.')
p('<b>3. The habit case is weak.</b> Growth is right that 85.7% of night customers ordered at night twice or more. But the control group held flat at about 0.08 night orders per user a week, with no build-up. Total weekly night orders fell from 3,946 to 3,538 (−10%) as the free-delivery boost faded, and daytime orders did not rise significantly.')
tb([['Per 8 weeks (modelled)','Cost-sheet basis','After refunds'],['Today','−₹6.32 lakh','−₹10.11 lakh'],['₹25 fee, all 16 stores','−₹3.68 lakh','−₹7.21 lakh'],['Recommended trial, all demand kept','+₹3.26 lakh','+₹0.97 lakh'],['Recommended trial, 90% of demand kept','+₹2.16 lakh','+₹0.10 lakh'],['Stop night delivery','0','0']],[230,130,130])
p('<b>Risks.</b> The upside is thin: after refunds, the trial needs about 90% of current Bengaluru and Mumbai demand to move to 3 stores, and no store closure has been tested. Closing two cities may lose customers who also order by day (not measured). Night refunds are higher (2.72% vs 1.81%). Night on-time is 80% only against a 15-minute promise; 28% arrive within 10 minutes, against 67% by day. All four cities launched together, so there is no no-night comparison. If Finance values certainty over the small upside, stopping night delivery entirely is defensible.')
story.append(PageBreak())

h1('M1. Data quality')
p('340,249 raw rows → 336,547 after removing duplicates → 335,647 after removing test orders → 316,981 delivered, 8,661 cancelled, 10,005 refund rows.')
tb([['Issue','Rows affected','Fix'],
['Duplicate order_id (1,133 byte-identical; the rest re-exported with a different source, time zone format or city spelling)','3,702 extra rows removed (incl. 123 refund rows)','One row per order_id. Time (in IST), city, value, status and delivery time agree across copies'],
['City aliases, case, trailing spaces','102,359 raw rows','Mapped to Bengaluru, Mumbai, Gurugram, Hyderabad'],
['legacy_pos timestamps in UTC; app in IST','102,224 raw rows','Add 5 h 30 m. Left uncorrected, 17,710 raw rows would be in the wrong day/night band'],
['Refunds as separate negative rows stamped 6 h after the order','10,005 after dedup; 4,303 fall in a different band from their order','Link by order_id (strip -R) and use the parent order’s time, city and band'],
['Test orders (C_TEST_QA, ₹1)','917 raw; 900 after dedup','Removed (the other 17 were duplicate copies)'],
['Missing delivered_minutes','18,921 raw rows (all non-delivered statuses)','Left empty; analysis uses delivered orders only']],[215,120,160])
h('Definitions and judgement calls')
p('Contribution = 22% × (GMV − discount) + delivery fee − rider cost by hour − ₹7 packaging − night store cost. Night store cost is ₹2,300 × 16 stores × 56 nights = ₹20,60,800 since launch; all 896 store-nights had at least one order. Refunds are not deducted in the headline figures because the cost sheet’s net revenue definition does not include them; the refund-adjusted view is shown alongside. Cancelled orders carry no revenue or cost, as the cost sheet gives no cancellation cost.')

h1('M2. Unit economics (since launch, ₹ per order)')
o=pd.read_parquet('data/orders_clean.parquet'); o=o[o.since_launch].copy()
o['band']=pd.cut(o.hr,[-1,3,11,17,21,23],labels=['00-04','06-12','12-18','18-22','22-24'])
cols=['gmv','discount','net_revenue','rider_cost','packaging_cost','night_store_cost','contribution']
g=o.groupby('band',observed=True)[cols].mean()
tb([['Band','GMV','Discount','Net revenue','Rider','Packaging','Store','Contribution']]+[[i]+[f'{v:.2f}' for v in r] for i,r in g.iterrows()])
c=o.pivot_table(index='band',columns='city',values='contribution',observed=True)
p('Contribution per order by hour band and city:')
tb([['Band']+list(c.columns)]+[[i]+[f'{v:.2f}' for v in r] for i,r in c.iterrows()])
p('<b>Night orders are not margin-positive</b> once store cost is included (₹−21.52). They are positive before it (₹+48.71). Including refunds, night is ₹−34.44 and day ₹+86.76.')

h1('M3. The 12 answers')
tb([['#','Question','Answer'],
[1,'Delivered orders after cleaning','316,981'],
[2,'Net GMV by city since launch','Bengaluru ₹3,21,23,771.74; Mumbai ₹2,91,64,027.49; Gurugram ₹1,70,17,372.66; Hyderabad ₹1,68,15,852.52'],
[3,'Night share of orders','16.89%'],[4,'AOV night / day','₹475.08 / ₹575.30'],[5,'On-time night / day','80.31% / 66.58%'],
[6,'Contribution per order night / day','₹−21.52 / ₹97.17'],[7,'Worst city per night order','Hyderabad (₹−52.14)'],
[8,'Night repeat rate','85.72% (7,687 of 8,968)'],[9,'Refund rate night / day','2.719% / 1.810%'],[10,'Duplicate rows removed','3,702'],
[11,'Raw UTC rows','102,224'],[12,'Night orders per assigned user','Free 0.7467, control 0.6501, lift 14.85%']],[25,190,280])
p('Queries for each answer are in the appendix and in sql/02_questions.sql. analysis/verify.py recomputes the answers separately in pandas.')

h1('M4. Experiment readout')
p('Users were assigned on 28 September: 20,902 control and 21,098 free delivery. Sample-ratio check p = 0.34; city mix p = 0.49; pre-launch orders p = 0.83 and pre-launch GMV p = 0.53. Signup tenure differs slightly (253.6 vs 256.6 days, p = 0.009, standardised difference −0.026). Adjusting for tenure, pre-period orders and city leaves the effect unchanged (+0.097 night orders per user, CI 0.067 to 0.126).')
r=pd.read_csv('data/experiment_results.csv')
tb([['Metric','Control','Free','Difference (95% CI)','p']]+[[x.metric,f'{x.control:.3f}',f'{x.free:.3f}',f'{x["diff"]:+.3f} ({x.ci_lo:+.3f}, {x.ci_hi:+.3f})','<0.001' if x.p<.001 else f'{x.p:.3f}'] for _,x in r.iterrows()],[175,55,55,160,45])
p('Intention-to-treat at user level; per-order metrics use a customer-clustered ratio estimator and are descriptive, since the treatment can change who orders. Margins here are before the fixed store cost. CUPED (pre-launch orders) gives day margin +₹5.42 (CI 0.51 to 10.32), which is borderline; total margin stays negative at −₹7.06. Many metrics were tested without multiplicity correction.')
h('Novelty effect')
w=pd.read_csv('data/weekly_lift.csv')
tb([['Week','Control','Free','Lift %','95% CI']]+[[int(x.week_no),f'{x.control:.4f}',f'{x.free_delivery:.4f}',f'{x.lift_pct:.1f}',f'{x.lo:.1f} to {x.hi:.1f}'] for _,x in w.iterrows()])
p('The lift declines by about 4.3 points a week (p = 0.002, linear fit on 8 points). The 14.9% average overstates the lasting effect. <b>Could the result be wrong?</b> Yes: 8 weeks may not show the long-run habit; users may talk to each other or share stores and riders across arms; and removing a fee waiver from users who have had it may not behave like never offering it.')

h1('M5. Dashboard')
p('app.py (Streamlit): orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by period, city, hour band, week and experiment group, with drill-down from city to store to hour to orders.')

h1('Bonus')
p('<b>Do night users order more by day?</b> No. Since launch they placed 3.44 day orders each against 3.44 for others. Their change from before launch, relative to others, is −0.053 orders (95% CI −0.114 to +0.008). This is observational.')
f=pd.read_csv('data/forecast.csv'); t=f.groupby('city').forecast.sum()/4
p('<b>4-week night demand forecast</b> (trailing 28-day city level × weekday pattern, assuming the current policy): per week, '+', '.join(f'{k} {v:.0f}' for k,v in t.items())+'. Two 14-day backtests gave a weighted absolute error of 7.7% and 7.9% on daily city orders. It does not model holidays such as New Year. The “ask the data” chat was not built.')

h1('M7. AI judgment')
p('<b>Where AI helped.</b> Claude (an AI model) profiled the data and wrote the SQL, statistics, dashboard and first draft of this report.')
p('<b>How it was checked.</b> The 12 answers were recomputed in a second pandas script from the raw CSVs, and they matched. Duplicate copies were tested for conflicting values, refunds for orphans and over-refunds, and the dashboard was run with filters applied. Both code paths were written by the same AI from the same definitions, so this catches coding slips, not a wrong definition.')
p('<b>Where AI was wrong.</b> An early check flagged 632 night-time rows from stores with no night shift, which looked like a data error. It was the check that was wrong: it included refund rows, stamped 6 hours after daytime orders. No delivered night order came from such a store. This led to refunds being assigned by the parent order’s time. A draft of the memo also read the 10% fall in weekly night orders as a weak habit; the split by group showed control was flat and the fall came from the free-delivery effect fading.')
story.append(PageBreak()); h1('Appendix: queries')
for block in pathlib.Path('sql/02_questions.sql').read_text().split('-- @')[1:]:
    n,s=block.split('\n',1); h(n); story.append(Preformatted(s.strip(),S['Code'],maxLineLength=115,newLineChars=''))
SimpleDocTemplate('report/Zippto_Night_Owl_Report.pdf',pagesize=A4,leftMargin=45,rightMargin=45,topMargin=40,bottomMargin=40).build(story)

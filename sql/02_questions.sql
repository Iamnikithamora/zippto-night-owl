-- @Q1
select count(*) as delivered_orders from orders_clean;
-- @Q2
select city, round(sum(gmv),2) gmv, round(sum(refunded),2) refunds, round(sum(gmv-refunded),2) net_gmv
from orders_clean where since_launch group by city order by net_gmv desc;
-- @Q3
select round(100.0*avg(is_night::int),2) as night_share_pct from orders_clean where since_launch;
-- @Q4
select if(is_night,'night','day') band, round(avg(gmv),2) aov, count(*) orders
from orders_clean where since_launch group by 1 order by 1;
-- @Q5
select if(is_night,'night','day') band, round(100*avg(on_time),2) on_time_pct
from orders_clean where since_launch group by 1 order by 1;
-- @Q6
with o as (select is_night, count(*) n, sum(net_revenue-rider_cost-packaging_cost) m
           from orders_clean where since_launch group by 1),
s as (select count(*)*2300.0 as store_cost from store_nights)  -- every enabled store-night, even empty ones
select if(is_night,'night','day') band, n as orders,
  round((m - if(is_night, store_cost, 0))/n, 2) as contribution_per_order
from o, s order by 1;
-- @Q7
with o as (select city, count(*) n, sum(net_revenue-rider_cost-packaging_cost) m
           from orders_clean where since_launch and is_night group by 1),
s as (select city, count(*)*2300.0 as store_cost from store_nights group by 1)
select city, n as night_orders, round((m-store_cost)/n,2) as contribution_per_night_order
from o join s using(city) order by 3;
-- @Q8
with u as (select customer_id, count(*) n from orders_clean where since_launch and is_night group by 1)
select count(*) night_customers, count(*) filter (where n>=2) repeaters,
  round(100.0*count(*) filter (where n>=2)/count(*),2) as repeat_pct from u;
-- @Q9
select if(is_night,'night','day') band, round(100*sum(refunded)/sum(gmv),3) refund_rate_pct
from orders_clean where since_launch group by 1 order by 1;
-- @Q10
select (select count(*) from typed) - (select count(*) from dedup) as duplicate_rows_removed;
-- @Q11
select count(*) as utc_raw_rows from typed where was_utc;
-- @Q12
with a as (select experiment_group g, count(*) users from read_csv('data/raw/experiment_assignment.csv') group by 1),
o as (select experiment_group g, count(*) n from orders_clean where since_launch and is_night group by 1),
r as (select g, users, n, n*1.0/users as per_user from a join o using(g))
select g, users, n as night_orders, round(per_user,4) night_orders_per_user,
  round(100*(per_user/max(per_user) filter (where g='control') over () - 1),2) as lift_pct
from r order by g;

-- DuckDB. Run through analysis/build.py (expects the raw CSVs in data/raw/).
create or replace table raw as
select * from read_csv('data/raw/orders.csv', header=true, all_varchar=true);

create or replace table city_map(alias varchar, city_clean varchar);
insert into city_map values ('mumbai','Mumbai'),('bombay','Mumbai'),('bengaluru','Bengaluru'),
 ('bangalore','Bengaluru'),('blr','Bengaluru'),('gurugram','Gurugram'),('gurgaon','Gurugram'),
 ('hyderabad','Hyderabad'),('hyd','Hyderabad');

-- Timestamps ending in Z (legacy_pos) are UTC: add 5h30 to get IST.
create or replace table typed as
select order_id, customer_id, store_id, rider_id, source_system, status, m.city_clean as city, r.city as city_raw,
  case when created_at like '%Z'
       then strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + interval 330 minute
       else strptime(created_at,'%Y-%m-%d %H:%M:%S') end as ts_ist,
  created_at like '%Z' as was_utc,
  gmv::double gmv, discount::double discount, delivery_fee::double delivery_fee,
  nullif(promo_code,'') promo_code, promised_minutes::int promised_minutes,
  try_cast(delivered_minutes as double) delivered_minutes, is_test::boolean is_test
from raw r left join city_map m on lower(trim(r.city)) = m.alias;

-- One row per order_id. The copies agree on time (after IST conversion), city, value and status.
create or replace table dedup as
select * from typed qualify row_number() over (partition by order_id order by was_utc) = 1;

create or replace table nontest as select * from dedup where not is_test;

-- Refunds are negative rows ('<order_id>-R') stamped 6h after the order.
-- They are attributed to the ORIGINAL order, so they keep its day/night band.
create or replace table refunds as
select replace(order_id,'-R','') as order_id, -sum(gmv) as refunded
from nontest where status='REFUNDED' group by 1;

create or replace table store_nights as
select s.store_id, s.city, d::date as night_date
from read_csv('data/raw/stores.csv') s,
     range(date '2026-09-28', date '2026-11-23', interval 1 day) t(d)
where s.night_enabled;

create or replace table orders_clean as
with o as (
  select n.*, hour(ts_ist) as hr, hour(ts_ist) < 4 as is_night,
    ts_ist >= timestamp '2026-09-28' as since_launch,
    date_diff('day', date '2026-08-03', ts_ist::date)//7 + 1 as week_no,
    coalesce(f.refunded,0) as refunded
  from nontest n left join refunds f using(order_id)
  where status='DELIVERED'),
c as (select hour::int as hr, rider_cost_per_order::double as rider_cost from read_csv('data/raw/cost_rider_by_hour.csv')),
k as (select store_id, ts_ist::date as night_date, count(*) n from o where is_night and since_launch group by all)
select o.*, c.rider_cost, 7.0 as packaging_cost,
  0.22*(gmv-discount) + delivery_fee as net_revenue,
  case when is_night and since_launch then 2300.0/k.n else 0 end as night_store_cost,
  0.22*(gmv-discount) + delivery_fee - c.rider_cost - 7.0
    - case when is_night and since_launch then 2300.0/k.n else 0 end as contribution,
  (delivered_minutes <= promised_minutes)::int as on_time,
  e.experiment_group
from o left join c using(hr)
left join k on k.store_id=o.store_id and k.night_date=o.ts_ist::date
left join read_csv('data/raw/experiment_assignment.csv') e using(customer_id);

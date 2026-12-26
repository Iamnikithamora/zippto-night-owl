# Answer table

## Q1

```sql
select count(*) as delivered_orders from orders_clean;
```

|   delivered_orders |
|-------------------:|
|             316981 |

## Q2

```sql
select city, round(sum(gmv),2) gmv, round(sum(refunded),2) refunds, round(sum(gmv-refunded),2) net_gmv
from orders_clean where since_launch group by city order by net_gmv desc;
```

| city      |         gmv |   refunds |     net_gmv |
|:----------|------------:|----------:|------------:|
| Bengaluru | 3.27689e+07 |    645157 | 3.21238e+07 |
| Mumbai    | 2.97502e+07 |    586163 | 2.9164e+07  |
| Gurugram  | 1.73517e+07 |    334294 | 1.70174e+07 |
| Hyderabad | 1.7133e+07  |    317167 | 1.68159e+07 |

## Q3

```sql
select round(100.0*avg(is_night::int),2) as night_share_pct from orders_clean where since_launch;
```

|   night_share_pct |
|------------------:|
|             16.89 |

## Q4

```sql
select if(is_night,'night','day') band, round(avg(gmv),2) aov, count(*) orders
from orders_clean where since_launch group by 1 order by 1;
```

| band   |    aov |   orders |
|:-------|-------:|---------:|
| day    | 575.3  |   144383 |
| night  | 475.08 |    29343 |

## Q5

```sql
select if(is_night,'night','day') band, round(100*avg(on_time),2) on_time_pct
from orders_clean where since_launch group by 1 order by 1;
```

| band   |   on_time_pct |
|:-------|--------------:|
| day    |         66.58 |
| night  |         80.31 |

## Q6

```sql
with o as (select is_night, count(*) n, sum(net_revenue-rider_cost-packaging_cost) m
           from orders_clean where since_launch group by 1),
s as (select count(*)*2300.0 as store_cost from store_nights)  -- every enabled store-night, even empty ones
select if(is_night,'night','day') band, n as orders,
  round((m - if(is_night, store_cost, 0))/n, 2) as contribution_per_order
from o, s order by 1;
```

| band   |   orders |   contribution_per_order |
|:-------|---------:|-------------------------:|
| day    |   144383 |                    97.17 |
| night  |    29343 |                   -21.52 |

## Q7

```sql
with o as (select city, count(*) n, sum(net_revenue-rider_cost-packaging_cost) m
           from orders_clean where since_launch and is_night group by 1),
s as (select city, count(*)*2300.0 as store_cost from store_nights group by 1)
select city, n as night_orders, round((m-store_cost)/n,2) as contribution_per_night_order
from o join s using(city) order by 3;
```

| city      |   night_orders |   contribution_per_night_order |
|:----------|---------------:|-------------------------------:|
| Hyderabad |           5061 |                         -52.14 |
| Gurugram  |           5239 |                         -50.65 |
| Mumbai    |           8973 |                          -9.41 |
| Bengaluru |          10070 |                          -1.77 |

## Q8

```sql
with u as (select customer_id, count(*) n from orders_clean where since_launch and is_night group by 1)
select count(*) night_customers, count(*) filter (where n>=2) repeaters,
  round(100.0*count(*) filter (where n>=2)/count(*),2) as repeat_pct from u;
```

|   night_customers |   repeaters |   repeat_pct |
|------------------:|------------:|-------------:|
|              8968 |        7687 |        85.72 |

## Q9

```sql
select if(is_night,'night','day') band, round(100*sum(refunded)/sum(gmv),3) refund_rate_pct
from orders_clean where since_launch group by 1 order by 1;
```

| band   |   refund_rate_pct |
|:-------|------------------:|
| day    |             1.81  |
| night  |             2.719 |

## Q10

```sql
select (select count(*) from typed) - (select count(*) from dedup) as duplicate_rows_removed;
```

|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

## Q11

```sql
select count(*) as utc_raw_rows from typed where was_utc;
```

|   utc_raw_rows |
|---------------:|
|         102224 |

## Q12

```sql
with a as (select experiment_group g, count(*) users from read_csv('data/raw/experiment_assignment.csv') group by 1),
o as (select experiment_group g, count(*) n from orders_clean where since_launch and is_night group by 1),
r as (select g, users, n, n*1.0/users as per_user from a join o using(g))
select g, users, n as night_orders, round(per_user,4) night_orders_per_user,
  round(100*(per_user/max(per_user) filter (where g='control') over () - 1),2) as lift_pct
from r order by g;
```

| g             |   users |   night_orders |   night_orders_per_user |   lift_pct |
|:--------------|--------:|---------------:|------------------------:|-----------:|
| control       |   20902 |          13589 |                  0.6501 |       0    |
| free_delivery |   21098 |          15754 |                  0.7467 |      14.85 |

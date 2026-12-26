"""Run from the repo root: python analysis/build.py"""
import duckdb, re, json, pathlib
con = duckdb.connect()
con.execute(pathlib.Path('sql/01_clean.sql').read_text())
q = lambda s: con.execute(s).df()
out = []
for block in pathlib.Path('sql/02_questions.sql').read_text().split('-- @')[1:]:
    name, sql = block.split('\n', 1)
    df = q(sql); print(name); print(df.to_string(index=False))
    out.append(f"## {name}\n\n```sql\n{sql.strip()}\n```\n\n{df.to_markdown(index=False)}\n")
pathlib.Path('report/answer_table.md').write_text('# Answer table\n\n' + '\n'.join(out))
q("""select order_id, customer_id, store_id, city, ts_ist, ts_ist::date as date, hr, week_no, since_launch, is_night,
  experiment_group, gmv, discount, delivery_fee, refunded, net_revenue, rider_cost, packaging_cost,
  night_store_cost, contribution, on_time from orders_clean order by ts_ist""").to_parquet('data/orders_clean.parquet', index=False, compression='zstd')
print('--- quality')
print(q("""select (select count(*) from typed) raw_rows, (select count(*) from dedup) after_dedup,
 (select count(*) from nontest) after_test, (select count(*) from nontest where status='DELIVERED') delivered,
 (select count(*) from nontest where status='CANCELLED') cancelled, (select count(*) from nontest where status='REFUNDED') refund_rows,
 (select count(*) from typed where city_raw<>city) city_fixed, (select count(*) from typed where is_test) test_raw,
 (select count(*) from dedup where is_test) test_after_dedup,
 (select count(*) from typed where was_utc and hour(ts_ist)<4) utc_night,
 (select count(*) from typed where was_utc and (hour(ts_ist)<4) <> (hour(ts_ist - interval 330 minute)<4)) utc_band_flip,
 (select count(*) from orders_clean o join nontest r on r.order_id=o.order_id||'-R' where (hour(r.ts_ist)<4)<>o.is_night) refund_band_flip,
 (select count(*) from (select order_id from typed group by all having count(*)>1)) dup_ids,
 (select count(*) from typed) - (select count(*) from (select distinct * exclude(city_raw), city_raw from typed)) exact_dups,
 (select count(*) from dedup where status='REFUNDED') refunds_all
""").T.to_string())

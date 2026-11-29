-- Returns bucketed averages since a timestamp as one JSON array (one row, so the
-- API row cap never truncates it). Callable only with the service-role key.
create or replace function public.export_window(bucket_minutes int, since_ts timestamptz)
returns jsonb
language sql
stable
set search_path = public
as $$
  select coalesce(jsonb_agg(jsonb_build_object(
           'sensor', b.sensor,
           'ts', b.bucket,
           'temp', round(b.temp::numeric, 2),
           'hum', round(b.hum::numeric, 1),
           'battery', round(b.battery::numeric, 0)
         ) order by b.sensor, b.bucket), '[]'::jsonb)
  from (
    select sensor,
           date_bin(make_interval(mins => bucket_minutes), ts, timestamptz '2000-01-01') as bucket,
           avg(temp) as temp,
           avg(hum) as hum,
           avg(battery) as battery
    from public.readings
    where ts >= since_ts
    group by sensor, bucket
  ) b;
$$;

grant select on public.readings to service_role;
revoke execute on function public.export_window(int, timestamptz) from public, anon, authenticated;
grant execute on function public.export_window(int, timestamptz) to service_role;

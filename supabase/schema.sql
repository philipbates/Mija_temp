-- Raw sensor readings, written by the ESP32 (anon key, insert-only).
create table if not exists public.readings (
  id      bigint generated always as identity primary key,
  sensor  text        not null,
  ts      timestamptz not null default now(),
  temp    real,
  hum     real,
  battery smallint
);

create index if not exists readings_sensor_ts_idx on public.readings (sensor, ts);

alter table public.readings enable row level security;

-- ESP32 uses the anon key: it may insert, but cannot read or modify rows.
drop policy if exists "anon can insert readings" on public.readings;
create policy "anon can insert readings"
  on public.readings
  for insert
  to anon
  with check (true);

grant insert on public.readings to anon;
grant usage on sequence public.readings_id_seq to anon;
revoke select, update, delete on public.readings from anon;

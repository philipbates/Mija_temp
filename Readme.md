# Mija Thermometer Project

I have several Mija thermometers and want to communicate with them over Bluetooth, display a 2D temperature map, and create historical temperature graphs.

I previously tried setting this up but did not document the process clearly. This is a fresh attempt.

## Firmware Resources

- [atc1441 ATC_MiThermometer](https://github.com/atc1441/atc_MiThermometer) — the main firmware resource; it also includes a web-based flashing tool.
- [PVVX ATC_MiThermometer](https://github.com/pvvx/ATC_MiThermometer) — a different firmware version with potentially better power management.
- [PVVX Telink Mi Flasher](https://pvvx.github.io/ATC_MiThermometer/TelinkMiFlasher.html)
- [atc1441 firmware releases](https://github.com/atc1441/ATC_MiThermometer/releases)

## Bluetooth Keys and Tokens

I extracted the Bluetooth keys and tokens with Xiaomi Cloud Tokens Extractor by Piotr Machowski:

```bash
bash <(curl -L https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor/raw/master/run.sh)
```

If setting up the Python virtual environment manually:

```bash
cd token_extractor
python3 -m venv venv
```

> **Verification:** Running `ls` shows a new `venv` folder alongside `token_extractor.py` and `requirements.txt`.

Activate the virtual environment:

```bash
source venv/bin/activate
```

> **Verification:** Your terminal prompt now starts with `(venv)`.

Install the dependencies and run the script:

```bash
pip install -r requirements.txt
python3 token_extractor.py
```

> **Verification:** The packages install without the externally-managed error, and the script prompts you for your Xiaomi Cloud credentials.

Exit the virtual environment when finished:

```bash
deactivate
```

> **Verification:** The `(venv)` prefix disappears from your terminal prompt.

Example extractor output:

```text
NAME:     Temperature & humidity sensor
ID:       blt.4.1ltovc365gk00
BLE KEY:  xxxxxxx
MAC:      A4:C1:38:69:01:81
TOKEN:    xxxxxxxx
MODEL:    miaomiaoce.sensor_ht.t2
```

It is not clear whether this model name identifies the installed firmware version.

The required ID and key were found by trial and error after extracting the values. The second entry in the extracted list was successful.

## Flashing Notes

### Initial Test

1. Open the PVVX Telink Mi Flasher.
2. Confirm the connection reports:

   ```text
   LYWSD03MMC HW:B1.6
   ```

3. Use **Activation** to obtain the token or flash new firmware.
4. Wait for temperature data and verify that the correct sensor is selected. One test is to warm a sensor in a pocket until it reports temperatures above 25 °C. Alternatively, remove the battery from the other sensors.

### Firmware Attempts

- Flashing directly to version 59 kept the LCD screen on.
- After flashing, the screen remained frozen for about one minute, then became blank.
- Removing and reinserting the battery caused an immediate reboot, but the original firmware returned.
- Some B1.6 hardware versions have flashing problems. The recommendation is to try ATC_48 or ATC_55 first.
- The ATC_48 and ATC_55 retries were unsuccessful.

### Successful Firmware Process

1. Flash with release 86 from the atc1441 firmware releases.
2. The LCD remains on with no blink. After about one minute, remove the battery and confirm that the LCD turns off.
3. Search for Bluetooth devices. The sensor should appear as an `ATC...` device.
4. Reconnect and use the Telink flasher as prompted to open another flashing page.
5. Download and flash ATC_59 firmware.

The version 59 firmware works successfully.

## PVVX/ATC1441 Sensor Configuration

- **Advertising type:** PVVX (Custom) or ATC1441.
- **Encrypted beacon:** Disabled.
- **Data:** Temperature, humidity, battery percentage, and battery voltage are transmitted in unencrypted `0x181A` service data packets.
- **Advertising interval:** 3000 ms. This balances reliable ESP32 reception with low average power use.
- **Measure interval:** 5, equivalent to 15 seconds because each step is 3 seconds. This provides frequent enough indoor readings while saving battery.
- **RF TX power:** 0 dB. Use +3 dB only if the sensor is behind thick walls or is otherwise far from the ESP32.
- **Recording/averaging:** Set recording of averaged measurements to flash memory to `0` (disabled), unless offline historical logging is required. The planned ESP32 setup does not need local sensor logging.
- **Persist settings:** Click **Save current settings in flash**, or confirm that **Send Config** writes the configuration to flash. This preserves the settings across battery changes.

## Project Plan

**Goal:** 9 Mija sensors (8 indoor, 1 outdoor) → ESP32 → Supabase → GitHub Pages page showing an interpolated colormap of the flat.

**Architecture**
- ESP32 (ESPHome) listens to sensor broadcasts over passive BLE, averages them, and posts to Supabase every 7 minutes.
- Supabase stores raw readings. The ESP32 uses an insert-only anon key (row-level security).
- A GitHub Action runs about every 15 minutes, reads Supabase with a service-role key from GitHub Secrets, and publishes JSON and a static page to GitHub Pages.

**Retention**
- Raw 7-minute readings for the past month.
- After that, 30-minute averages. Long-term storage is still to be decided.

**Views**
- Rolling 2-day and 10-day history.
- Interpolated colormap over the floor plan. The outdoor sensor is excluded from the indoor interpolation.

**Privacy:** the published site is public. Don't publish MAC addresses, keys, or tokens.

**Files**
- [supabase/schema.sql](supabase/schema.sql): `public.readings` table, `(sensor, ts)` index, and insert-only RLS policies for `anon`
- [supabase/export.sql](supabase/export.sql): `public.export_window` RPC function and `service_role` grants
- [esphome/mija-sensor.yaml](esphome/mija-sensor.yaml): ESP32 passive BLE bridge config
- [esphome/secrets.yaml.example](esphome/secrets.yaml.example): template for `esphome/secrets.yaml` (git-ignored)
- [scripts/export_readings.py](scripts/export_readings.py): stdlib Python script exporting `2d.json`, `10d.json`, and `30d.json`
- [web/index.html](web/index.html): static `uPlot` dashboard (dataset, zoom, metric, and pan controls)
- [.github/workflows/publish-site.yml](.github/workflows/publish-site.yml): scheduled (every 15 min) export and GitHub Pages deployment
- `Alió13 (2).pdf`: flat floor plan for the planned 2D colormap

## Setup & Deployment Notes

### 1. Supabase Setup

1. Run [supabase/schema.sql](supabase/schema.sql) in the **Supabase SQL Editor**:
   - Creates `public.readings (id, sensor, ts, temp, hum, battery)` with an index on `(sensor, ts)`.
   - Enables Row Level Security (RLS) so the `anon` / publishable key can **only `INSERT`** (cannot `SELECT`, `UPDATE`, or `DELETE`).
2. Run [supabase/export.sql](supabase/export.sql) in the **Supabase SQL Editor**:
   - Creates `public.export_window(bucket_minutes int, since_ts timestamptz)` using `date_bin` to aggregate averages (`temp`, `hum`, `battery`) per sensor and return a single `jsonb` array (avoiding PostgREST's default 1,000-row response cap).
   - Grants `SELECT` on `public.readings` and `EXECUTE` on `public.export_window` to `service_role`, and revokes execution from `public`, `anon`, and `authenticated`.

#### API Keys Gotcha (`sb_publishable_*` / `sb_secret_*` vs legacy JWTs)
- Supabase's newer `sb_publishable_...` and `sb_secret_...` keys are **opaque API keys, not JWTs**.
- Send them in the `apikey` header **only**. Passing `sb_secret_...` in `Authorization: Bearer` causes PostgREST to try parsing it as a JWT and fail with **`HTTP 401 Unauthorized`**.
- [esphome/mija-sensor.yaml](esphome/mija-sensor.yaml) sends only `apikey: !secret supabase_publishable_key`.
- [scripts/export_readings.py](scripts/export_readings.py) automatically omits `Authorization: Bearer` when the key starts with `sb_`, while still sending it if a legacy `service_role` JWT (`eyJ...`) is used.

### 2. ESP32 Bridge & Adding Sensors

1. Copy [esphome/secrets.yaml.example](esphome/secrets.yaml.example) to `esphome/secrets.yaml` and fill in:
   - `wifi_ssid`, `wifi_password`, `api_encryption_key`, `ota_password`
   - `supabase_readings_url`: `https://<project-ref>.supabase.co/rest/v1/readings`
   - `supabase_publishable_key`: `sb_publishable_...` from **Supabase → Project Settings → API Keys**
   - `sensor_<name>_mac`: sensor MAC address in uppercase with colons (e.g. `A4:C1:38:00:00:00`)
2. To add another un-flashed sensor:
   - Flash and configure it using the **Flashing Notes** and **PVVX/ATC1441 Sensor Configuration** steps above, and note its MAC address.
   - Add its MAC to `esphome/secrets.yaml`:

     ```yaml
     sensor_kitchen_mac: "A4:C1:38:11:22:33"
     ```

   - In [esphome/mija-sensor.yaml](esphome/mija-sensor.yaml), add matching entries in four places:
     1. Four accumulator globals under `globals:` (sums are reset after each post):

        ```yaml
        - id: kitchen_sum_temp
          type: float
          restore_value: no
          initial_value: '0'
        - id: kitchen_sum_hum
          type: float
          restore_value: no
          initial_value: '0'
        - id: kitchen_sum_batt
          type: float
          restore_value: no
          initial_value: '0'
        - id: kitchen_samples
          type: int
          restore_value: no
          initial_value: '0'
        ```

     2. A `sensor:` entry whose temperature, humidity and battery each have an `on_value` that adds to the sums (temperature also counts the sample):

        ```yaml
        sensor:
          - platform: atc_mithermometer
            mac_address: !secret sensor_kitchen_mac
            id: kitchen_mithermometer
            temperature:
              id: kitchen_temp
              name: "Kitchen temperature"
              on_value:
                then:
                  - lambda: 'id(kitchen_sum_temp) += x; id(kitchen_samples) += 1;'
            humidity:
              id: kitchen_hum
              name: "Kitchen humidity"
              on_value:
                then:
                  - lambda: 'id(kitchen_sum_hum) += x;'
            battery_level:
              id: kitchen_battery
              name: "Kitchen battery"
              on_value:
                then:
                  - lambda: 'id(kitchen_sum_batt) += x;'
        ```

     3. A block in the `publish_readings` script that posts the mean and resets the sums. It skips the post and logs a WARN if no packets arrived in the window:

        ```yaml
        - if:
            condition:
              lambda: 'return id(kitchen_samples) > 0;'
            then:
              - script.execute:
                  id: post_reading
                  sensor_name: "kitchen"
                  temp: !lambda 'return id(kitchen_sum_temp) / id(kitchen_samples);'
                  hum: !lambda 'return id(kitchen_sum_hum) / id(kitchen_samples);'
                  battery: !lambda 'return (int) (id(kitchen_sum_batt) / id(kitchen_samples) + 0.5f);'
                  attempt: 1
              - lambda: 'id(kitchen_sum_temp) = 0; id(kitchen_sum_hum) = 0; id(kitchen_sum_batt) = 0; id(kitchen_samples) = 0;'
            else:
              - logger.log:
                  level: WARN
                  tag: mija
                  format: "No kitchen packets in the last 7 min"
        ```

     4. Recheck the config with `esphome config esphome/mija-sensor.yaml`.

   - Reflash/OTA the ESP32. No changes are needed in SQL, Python, or HTML—the export and chart group by `sensor` dynamically.

### 3. GitHub Actions & Pages

1. In GitHub **Settings → Secrets and variables → Actions**, add:
   - `SUPABASE_URL`: `https://<project-ref>.supabase.co` (base project URL, without `/rest/v1/readings`)
   - `SUPABASE_SECRET_KEY`: `sb_secret_...` from **Supabase → Project Settings → API Keys**
2. In GitHub **Settings → Pages**, set **Source** to **GitHub Actions**.
3. [.github/workflows/publish-site.yml](.github/workflows/publish-site.yml) runs every 15 minutes (`*/15 * * * *`), on manual `workflow_dispatch`, and on pushes to `main` touching `web/**`, `scripts/**`, or the workflow file itself.
4. [scripts/export_readings.py](scripts/export_readings.py) writes three static datasets into `site/data/`:
   - `2d.json`: 7-minute buckets over 2 days
   - `10d.json`: 7-minute buckets over 10 days
   - `30d.json`: 30-minute buckets over 30 days
5. [web/index.html](web/index.html) loads `uPlot` (`1.6.31`), pivots the JSON rows into per-sensor time series, and provides dataset (`2 d` / `10 d` / `30 d`), zoom (`6 h` / `1 d` / `2 d` / `10 d` / `All`), metric (`Temperature` / `Humidity`), and pan-slider controls.

#### Troubleshooting Actions Failures
- **`HTTP 401 Unauthorized`**: Usually caused by either sending `sb_secret_...` in `Authorization: Bearer` (fixed in [scripts/export_readings.py](scripts/export_readings.py)) or a missing/empty `SUPABASE_SECRET_KEY` / `SUPABASE_URL` GitHub secret.
- **`HTTP 403 Forbidden: permission denied for table readings`**: Run the grant (included in [supabase/export.sql](supabase/export.sql)) in the Supabase SQL Editor:

  ```sql
  grant select on public.readings to service_role;
  ```

**Status**
- [x] Supabase schema (`readings` table + insert-only RLS)
- [x] Supabase export RPC (`export_window`) and `service_role` grants
- [x] ESPHome config for one sensor (`salon`)
- [x] Static JSON export script (`scripts/export_readings.py`)
- [x] GitHub Action and Pages deployment (`publish-site.yml`)
- [x] Historical line-chart page (`web/index.html`)
- [ ] Flash ESP32 and verify rows in Supabase
- [ ] Add the other 8 sensors
- [ ] 30-minute rollup / retention job
- [ ] 2D floor-plan colormap page

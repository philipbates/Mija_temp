# Mija Thermometer Project

I have several Mija thermometers and want to communicate with them over Bluetooth, display a 2D temperature map, and create historical temperature graphs.

I previously tried setting this up but did not document the process clearly. This is a fresh attempt.

## Firmware Resources

- [atc1441 ATC_MiThermometer](https://github.com/atc1441/atc_MiThermometer) — the main firmware resource; it also includes a web-based flashing tool.
- [PVVX ATC_MiThermometer](https://github.com/pvvx/ATC_MiThermometer) — a different firmware version with potentially better power management.
- [PVVX Telink Mi Flasher](https://pvvx.github.io/ATC_MiThermometer/TelinkMiFlasher.html)
- [atc1441 firmware releases](https://github.com/atc1441/ATC_MiThermometer/releases)

## Bluetooth Keys and Tokens

I extracted the Bluetooth keys and tokens with Xiaomi Cloud Tokens Extractor by Piotr Machowski.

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
- ESP32 (ESPHome) reads sensors over passive BLE and posts to Supabase every 1 minute.
- Supabase stores raw readings. The ESP32 uses an insert-only anon key (row-level security).
- A GitHub Action runs about every 15 minutes, reads Supabase with a secret key (or legacy service-role key) from GitHub Secrets, and publishes JSON and a static page to GitHub Pages. Set repository secrets `SUPABASE_URL` and `SUPABASE_SECRET_KEY` to the project URL and its secret key.

**Retention**
- Raw 1-minute readings for the past month.
- After that, 30-minute averages. Long-term storage is still to be decided.

**Views**
- Rolling 2-day and 10-day history.
- Interpolated colormap over the floor plan. The outdoor sensor is excluded from the indoor interpolation.

**Privacy:** the published site is public. Don't publish MAC addresses, keys, or tokens.

**Files**
- [supabase/schema.sql](supabase/schema.sql): readings table and policies
- [esphome/mija-sensor.yaml](esphome/mija-sensor.yaml): ESP32 config (copy `esphome/secrets.yaml.example` to `esphome/secrets.yaml`)

**Status**
- [x] Supabase schema
- [x] ESPHome config for one sensor
- [ ] Flash ESP32 and verify rows in Supabase
- [ ] Add the other 8 sensors
- [ ] 30-minute rollup job
- [ ] GitHub Action and Pages deployment
- [ ] Colormap page





   

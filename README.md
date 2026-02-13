# Domoticz OpenMeteo Weather Plugin

A Domoticz Python plugin that fetches current weather data from the [Open-Meteo API](https://open-meteo.com/) using your Domoticz GPS coordinates. No API key required.

## Features

- **No API key** — Open-Meteo is free for non-commercial use
- **Automatic GPS** — reads coordinates from Domoticz system settings
- **Best model auto-selection** — Open-Meteo picks the highest resolution weather model for your location
- **Non-blocking** — uses native `Domoticz.Connection` (HTTPS), no pip packages needed
- **Room plan** — automatically creates and populates a Domoticz room plan

## Devices Created

| Device | Type | Description |
|--------|------|-------------|
| Temp+Hum+Baro | THB (84/1) | Temperature, humidity, barometric pressure with forecast |
| Wind | Wind+Temp+Chill (86/4) | Speed, direction, gusts, temperature, wind chill |
| Rain | Rain (85/1) | Rain rate and accumulated rainfall |
| Visibility | Visibility (243/1) | Viewing distance in km |
| Cloud Cover | Percentage (243/6) | Cloud coverage percentage |
| Weather | Text (243/19) | Current weather condition (WMO code → text) |

## Installation

```bash
cd domoticz/plugins
git clone https://github.com/lemassykoi/Domoticz-OpenMeteo-Plugin.git
# Restart Domoticz
sudo systemctl restart domoticz
```

## Configuration

1. **Prerequisite**: Set your GPS coordinates in Domoticz → Settings → System → Location
2. Add hardware: Setup → Hardware → select **OpenMeteo Weather**
3. Configure:
   - **Poll Interval**: seconds between API calls (default: 300, minimum: 60). API data updates every 15 minutes.
   - **Room Plan Name**: name for the auto-created room plan (default: "OpenMeteo")
   - **Debug**: logging level

## Data Source

Open-Meteo automatically selects the best weather model for your location:

| Model | Provider | Resolution | Update Frequency |
|-------|----------|------------|-----------------|
| ARPEGE & AROME | Météo-France | 1–25 km | Every hour |
| ICON | DWD (Germany) | 2–11 km | Every 3 hours |
| GFS & HRRR | NOAA (USA) | 3–25 km | Every hour |
| HARMONIE | KNMI / DMI | 2 km | Every hour |
| MET Nordic | MET Norway | 1 km | Every hour |

Current conditions are based on 15-minutely weather model data.

## Rain Accumulator

The rain counter is accumulated across polls and persisted via `Domoticz.Configuration()` so it survives plugin restarts. The counter resets only when Domoticz is reinstalled or the plugin configuration is cleared.

## License

MIT — see [LICENSE](LICENSE)

# OpenMeteo Weather Data Collector
#
# Author: lemassykoi
#
"""
<plugin key="OpenMeteo" name="OpenMeteo Weather" author="lemassykoi" version="1.0.0"
        externallink="https://github.com/lemassykoi/Domoticz-OpenMeteo-Plugin">
    <description>
        <h2>OpenMeteo Weather Plugin</h2><br/>
        Fetches current weather data from the OpenMeteo API using Domoticz GPS coordinates.<br/>
        No API key required.<br/>
        <h3>Devices</h3>
        <ul style="list-style-type:square">
            <li><b>Temp+Hum+Baro</b>: Temperature, humidity, and barometric pressure</li>
            <li><b>Wind</b>: Wind speed, direction, gusts, and wind chill</li>
            <li><b>Rain</b>: Current rain rate and accumulated rainfall</li>
            <li><b>Visibility</b>: Viewing distance</li>
            <li><b>Cloud Cover</b>: Cloud coverage percentage</li>
            <li><b>Weather</b>: Current weather condition description</li>
        </ul>
        <h3>Configuration</h3>
        <ul style="list-style-type:square">
            <li>GPS coordinates are read from Domoticz Settings (Settings &gt; System &gt; Location)</li>
            <li><b>Poll Interval</b>: How often to fetch data (default 300s). API updates every 15 minutes.</li>
            <li><b>Room Plan Name</b>: Domoticz room plan for organizing devices</li>
        </ul>
    </description>
    <params>
        <param field="Mode1" label="Poll Interval (seconds)" width="75px" required="true" default="300"/>
        <param field="Mode2" label="Language" width="150px">
            <options>
                <option label="Auto (Domoticz)" value="" default="true"/>
                <option label="English" value="en"/>
                <option label="Français" value="fr"/>
                <option label="Deutsch" value="de"/>
                <option label="Nederlands" value="nl"/>
                <option label="Español" value="es"/>
            </options>
        </param>
        <param field="Mode4" label="Room Plan Name" width="200px" required="false" default="OpenMeteo"/>
        <param field="Mode6" label="Debug" width="150px">
            <options>
                <option label="None" value="0" default="true"/>
                <option label="Plugin Debug" value="2"/>
                <option label="All" value="1"/>
            </options>
        </param>
    </params>
</plugin>
"""

import Domoticz  # type: ignore
import json
import urllib.parse

HEARTBEAT_SECONDS = 30

API_HOST = "api.open-meteo.com"
API_PATH = "/v1/forecast"
CURRENT_VARS = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,"
    "precipitation,rain,weather_code,cloud_cover,surface_pressure,"
    "wind_speed_10m,wind_direction_10m,wind_gusts_10m,visibility"
)

UNIT_THB = 1
UNIT_WIND = 2
UNIT_RAIN = 3
UNIT_VISIBILITY = 4
UNIT_CLOUD = 5
UNIT_WEATHER = 6

DEVICE_NAMES = {
    "en": {UNIT_THB: "Outside", UNIT_WIND: "Wind", UNIT_RAIN: "Rain",
           UNIT_VISIBILITY: "Visibility", UNIT_CLOUD: "Cloud Cover", UNIT_WEATHER: "Weather"},
    "fr": {UNIT_THB: "Extérieur", UNIT_WIND: "Vent", UNIT_RAIN: "Pluie",
           UNIT_VISIBILITY: "Visibilité", UNIT_CLOUD: "Couverture nuageuse", UNIT_WEATHER: "Météo"},
    "de": {UNIT_THB: "Draußen", UNIT_WIND: "Wind", UNIT_RAIN: "Regen",
           UNIT_VISIBILITY: "Sichtweite", UNIT_CLOUD: "Bewölkung", UNIT_WEATHER: "Wetter"},
    "nl": {UNIT_THB: "Buiten", UNIT_WIND: "Wind", UNIT_RAIN: "Regen",
           UNIT_VISIBILITY: "Zichtbaarheid", UNIT_CLOUD: "Bewolking", UNIT_WEATHER: "Weer"},
    "es": {UNIT_THB: "Exterior", UNIT_WIND: "Viento", UNIT_RAIN: "Lluvia",
           UNIT_VISIBILITY: "Visibilidad", UNIT_CLOUD: "Nubosidad", UNIT_WEATHER: "Clima"},
}

WMO_DESCRIPTIONS = {
    "en": {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        56: "Light freezing drizzle", 57: "Dense freezing drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        66: "Light freezing rain", 67: "Heavy freezing rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
        80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        85: "Slight snow showers", 86: "Heavy snow showers",
        95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
    },
    "fr": {
        0: "Ciel dégagé", 1: "Plutôt dégagé", 2: "Partiellement nuageux", 3: "Couvert",
        45: "Brouillard", 48: "Brouillard givrant",
        51: "Bruine légère", 53: "Bruine modérée", 55: "Bruine dense",
        56: "Bruine verglaçante légère", 57: "Bruine verglaçante dense",
        61: "Pluie légère", 63: "Pluie modérée", 65: "Forte pluie",
        66: "Pluie verglaçante légère", 67: "Forte pluie verglaçante",
        71: "Neige légère", 73: "Neige modérée", 75: "Forte neige", 77: "Grains de neige",
        80: "Averses légères", 81: "Averses modérées", 82: "Averses violentes",
        85: "Averses de neige légères", 86: "Fortes averses de neige",
        95: "Orage", 96: "Orage avec grêle légère", 99: "Orage avec forte grêle",
    },
    "de": {
        0: "Klarer Himmel", 1: "Überwiegend klar", 2: "Teilweise bewölkt", 3: "Bedeckt",
        45: "Nebel", 48: "Raunebel",
        51: "Leichter Nieselregen", 53: "Mäßiger Nieselregen", 55: "Starker Nieselregen",
        56: "Leichter gefrierender Nieselregen", 57: "Starker gefrierender Nieselregen",
        61: "Leichter Regen", 63: "Mäßiger Regen", 65: "Starker Regen",
        66: "Leichter gefrierender Regen", 67: "Starker gefrierender Regen",
        71: "Leichter Schneefall", 73: "Mäßiger Schneefall", 75: "Starker Schneefall", 77: "Schneegriesel",
        80: "Leichte Regenschauer", 81: "Mäßige Regenschauer", 82: "Heftige Regenschauer",
        85: "Leichte Schneeschauer", 86: "Starke Schneeschauer",
        95: "Gewitter", 96: "Gewitter mit leichtem Hagel", 99: "Gewitter mit starkem Hagel",
    },
    "nl": {
        0: "Onbewolkt", 1: "Overwegend helder", 2: "Gedeeltelijk bewolkt", 3: "Bewolkt",
        45: "Mist", 48: "Aanvriezende mist",
        51: "Lichte motregen", 53: "Matige motregen", 55: "Dichte motregen",
        56: "Lichte aanvriezende motregen", 57: "Dichte aanvriezende motregen",
        61: "Lichte regen", 63: "Matige regen", 65: "Zware regen",
        66: "Lichte ijzel", 67: "Zware ijzel",
        71: "Lichte sneeuwval", 73: "Matige sneeuwval", 75: "Zware sneeuwval", 77: "Sneeuwkorrels",
        80: "Lichte regenbuien", 81: "Matige regenbuien", 82: "Hevige regenbuien",
        85: "Lichte sneeuwbuien", 86: "Zware sneeuwbuien",
        95: "Onweer", 96: "Onweer met lichte hagel", 99: "Onweer met zware hagel",
    },
    "es": {
        0: "Cielo despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado", 3: "Nublado",
        45: "Niebla", 48: "Niebla engelante",
        51: "Llovizna ligera", 53: "Llovizna moderada", 55: "Llovizna densa",
        56: "Llovizna helada ligera", 57: "Llovizna helada densa",
        61: "Lluvia ligera", 63: "Lluvia moderada", 65: "Lluvia fuerte",
        66: "Lluvia helada ligera", 67: "Lluvia helada fuerte",
        71: "Nevada ligera", 73: "Nevada moderada", 75: "Nevada fuerte", 77: "Granos de nieve",
        80: "Chubascos ligeros", 81: "Chubascos moderados", 82: "Chubascos violentos",
        85: "Chubascos de nieve ligeros", 86: "Chubascos de nieve fuertes",
        95: "Tormenta", 96: "Tormenta con granizo ligero", 99: "Tormenta con granizo fuerte",
    },
}

# Type 84 forecast: 0=Heavy Snow, 1=Snow, 2=Heavy Rain, 3=Rain,
# 4=Cloudy, 5=Some Clouds, 6=Sunny, 7=Unknown, 8=Unstable, 9=Stable
WMO_TO_FORECAST = {
    0: 6, 1: 6, 2: 5, 3: 4, 45: 4, 48: 4,
    51: 3, 53: 3, 55: 3, 56: 3, 57: 3,
    61: 3, 63: 3, 65: 2, 66: 3, 67: 2,
    71: 1, 73: 1, 75: 0, 77: 1,
    80: 3, 81: 3, 82: 2, 85: 1, 86: 0,
    95: 8, 96: 8, 99: 8,
}

COMPASS_POINTS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]

_domoticz_port = None


def get_domoticz_http_port():
    with open("/proc/self/cmdline", "rb") as f:
        args = [a.decode() for a in f.read().split(b'\x00') if a]
    for i, arg in enumerate(args):
        if arg == "-www" and i + 1 < len(args):
            return int(args[i + 1])
    return None


def deg_to_compass(deg):
    idx = int((deg + 11.25) / 22.5) % 16
    return COMPASS_POINTS[idx]


def humidity_status(hum, temp):
    if hum < 30:
        return 2  # Dry
    if hum > 70:
        return 3  # Wet
    if 40 <= hum <= 70 and 20 <= temp <= 26:
        return 1  # Comfort
    return 0  # Normal


def wmo_to_baro_forecast(code):
    return WMO_TO_FORECAST.get(code, 7)


def wmo_to_text(code, lang="en"):
    return WMO_DESCRIPTIONS.get(lang, WMO_DESCRIPTIONS["en"]).get(code, "Unknown")


class RoomPlanManager:
    def __init__(self):
        self.conn = None
        self.plan_name = ""
        self.state = "IDLE"
        self.plan_idx = None
        self.plan_device_set = set()
        self.pending_add = []

    def start(self, plan_name, port, created_device_idxs):
        self.plan_name = plan_name
        self.pending_add = [str(x) for x in created_device_idxs if x is not None]
        if not self.pending_add or not self.plan_name or not port:
            return
        self.conn = Domoticz.Connection(
            Name="DomoticzPlanHTTP", Transport="TCP/IP", Protocol="HTTP",
            Address="127.0.0.1", Port=str(port)
        )
        self.state = "GET_PLANS"
        self.conn.Connect()

    def on_connect(self, status, description):
        if status != 0:
            Domoticz.Error(f"PlanHTTP connect failed: {description}")
            self.state = "ERROR"
            return
        self._send_next()

    def on_message(self, data):
        if not isinstance(data, dict) or "Status" not in data:
            return
        if data["Status"] != "200":
            Domoticz.Error(f"PlanHTTP API returned HTTP {data['Status']}")
            self.state = "ERROR"
            return
        raw = data.get("Data", b"")
        try:
            obj = json.loads(raw if isinstance(raw, str) else raw.decode("utf-8"))
        except Exception as e:
            Domoticz.Error(f"PlanHTTP invalid JSON: {e}")
            self.state = "ERROR"
            return
        self._handle_response(obj)
        self._send_next()

    def _send_api(self, params):
        qs = urllib.parse.urlencode(params)
        self.conn.Send({"Verb": "GET", "URL": f"/json.htm?{qs}",
                        "Headers": {"Host": "127.0.0.1", "Accept": "application/json",
                                    "Connection": "keep-alive"}})

    def _send_next(self):
        if self.state in ("IDLE", "DONE", "ERROR"):
            return
        if self.state in ("GET_PLANS", "GET_PLANS_AFTER_CREATE"):
            self._send_api({"type": "command", "param": "getplans", "order": "name", "used": "true"})
        elif self.state == "ADD_PLAN":
            self._send_api({"type": "command", "param": "addplan", "name": self.plan_name})
        elif self.state == "GET_PLAN_DEVICES":
            self._send_api({"type": "command", "param": "getplandevices", "idx": int(self.plan_idx)})
        elif self.state == "ADD_DEVICE_NEXT":
            self._add_next_device()

    def _add_next_device(self):
        while self.pending_add:
            dev_idx = self.pending_add.pop(0)
            if dev_idx in self.plan_device_set:
                Domoticz.Debug(f"Device IDX {dev_idx} already in plan - skipping")
                continue
            Domoticz.Log(f"Adding device IDX {dev_idx} to plan IDX {self.plan_idx}...")
            self._send_api({"type": "command", "param": "addplanactivedevice",
                            "activeidx": int(dev_idx), "activetype": 0, "idx": int(self.plan_idx)})
            return
        self.state = "DONE"
        Domoticz.Log(f"Room plan '{self.plan_name}' sync complete.")

    def _handle_response(self, obj):
        if obj.get("status") != "OK" and self.state != "GET_PLAN_DEVICES":
            Domoticz.Error(f"PlanHTTP API error in state {self.state}: {obj}")
            self.state = "ERROR"
            return
        if self.state in ("GET_PLANS", "GET_PLANS_AFTER_CREATE"):
            found = None
            for p in obj.get("result", []) or []:
                if p.get("Name") == self.plan_name:
                    found = p.get("idx")
                    break
            if found:
                Domoticz.Log(f"Found room plan '{self.plan_name}' with IDX: {found}")
                self.plan_idx = found
                self.state = "GET_PLAN_DEVICES"
            elif self.state == "GET_PLANS":
                Domoticz.Log(f"Room plan '{self.plan_name}' not found. Creating it...")
                self.state = "ADD_PLAN"
            else:
                Domoticz.Error(f"Created plan '{self.plan_name}' but failed to find its IDX.")
                self.state = "ERROR"
        elif self.state == "ADD_PLAN":
            Domoticz.Log(f"Room plan '{self.plan_name}' created. Re-fetching IDX...")
            self.state = "GET_PLANS_AFTER_CREATE"
        elif self.state == "GET_PLAN_DEVICES":
            self.plan_device_set = set()
            for d in obj.get("result", []) or []:
                devidx = d.get("devidx")
                if devidx is not None:
                    self.plan_device_set.add(str(devidx))
            self.state = "ADD_DEVICE_NEXT"
        elif self.state == "ADD_DEVICE_NEXT":
            pass


class BasePlugin:
    def __init__(self):
        self.httpConn = None
        self.planMgr = RoomPlanManager()
        self.latitude = ""
        self.longitude = ""
        self.language = "en"
        self.poll_interval = 300
        self.heartbeat_count = 0
        self.beats_per_poll = 10
        self.rain_total = 0.0
        self.last_rain_time = ""

    def onStart(self):
        if Parameters["Mode6"] != "0":
            Domoticz.Debugging(int(Parameters["Mode6"]))
            DumpConfigToLog()

        lang = Parameters.get("Mode2", "").strip()
        if not lang:
            dz_lang = Settings.get("Language", "en")
            lang = dz_lang if dz_lang in WMO_DESCRIPTIONS else "en"
        self.language = lang
        Domoticz.Log(f"Weather language: {self.language}")

        loc = Settings.get("Location", "")
        if isinstance(loc, dict):
            self.latitude = str(loc.get("Latitude", ""))
            self.longitude = str(loc.get("Longitude", ""))
        elif isinstance(loc, str) and ";" in loc:
            parts = loc.split(";")
            self.latitude = parts[0].strip()
            self.longitude = parts[1].strip()

        if not self.latitude or not self.longitude or self.latitude == "0" or self.longitude == "0":
            Domoticz.Error("Domoticz GPS coordinates not set! Configure in Settings > System > Location.")
            return

        Domoticz.Log(f"Using GPS coordinates: {self.latitude}, {self.longitude}")

        try:
            self.poll_interval = max(60, int(Parameters["Mode1"]))
        except (ValueError, KeyError):
            self.poll_interval = 300
        self.beats_per_poll = max(1, self.poll_interval // HEARTBEAT_SECONDS)
        Domoticz.Log(f"Poll interval: {self.poll_interval}s ({self.beats_per_poll} heartbeats)")

        config = Domoticz.Configuration()
        self.rain_total = config.get("rain_total", 0.0)
        self.last_rain_time = config.get("last_rain_time", "")

        names = DEVICE_NAMES.get(self.language, DEVICE_NAMES["en"])
        created_device_idxs = []

        if UNIT_THB not in Devices:
            Domoticz.Device(Name=names[UNIT_THB], Unit=UNIT_THB, Type=84, Subtype=1, Used=1).Create()
            created_device_idxs.append(Devices[UNIT_THB].ID)

        if UNIT_WIND not in Devices:
            Domoticz.Device(Name=names[UNIT_WIND], Unit=UNIT_WIND, Type=86, Subtype=4, Used=1).Create()
            created_device_idxs.append(Devices[UNIT_WIND].ID)

        if UNIT_RAIN not in Devices:
            Domoticz.Device(Name=names[UNIT_RAIN], Unit=UNIT_RAIN, Type=85, Subtype=1, Used=1).Create()
            created_device_idxs.append(Devices[UNIT_RAIN].ID)

        if UNIT_VISIBILITY not in Devices:
            Domoticz.Device(Name=names[UNIT_VISIBILITY], Unit=UNIT_VISIBILITY, Type=243, Subtype=1, Used=1).Create()
            created_device_idxs.append(Devices[UNIT_VISIBILITY].ID)

        if UNIT_CLOUD not in Devices:
            Domoticz.Device(Name=names[UNIT_CLOUD], Unit=UNIT_CLOUD, TypeName="Percentage", Used=1).Create()
            created_device_idxs.append(Devices[UNIT_CLOUD].ID)

        if UNIT_WEATHER not in Devices:
            Domoticz.Device(Name=names[UNIT_WEATHER], Unit=UNIT_WEATHER, TypeName="Text", Used=1).Create()
            created_device_idxs.append(Devices[UNIT_WEATHER].ID)

        domoticz_http_port = get_domoticz_http_port()
        if domoticz_http_port is not None:
            Domoticz.Log(f"Domoticz detected HTTP Port: {domoticz_http_port}")
            global _domoticz_port
            _domoticz_port = domoticz_http_port
        else:
            Domoticz.Error("Failed to detect Domoticz HTTP Port")

        room_plan_name = Parameters.get("Mode4", "OpenMeteo").strip() or "OpenMeteo"
        if _domoticz_port and created_device_idxs:
            self.planMgr.start(room_plan_name, _domoticz_port, created_device_idxs)

        self.heartbeat_count = self.beats_per_poll
        Domoticz.Heartbeat(HEARTBEAT_SECONDS)
        Domoticz.Log("OpenMeteo plugin started")

    def onConnect(self, Connection, Status, Description):
        if Connection.Name == "DomoticzPlanHTTP":
            self.planMgr.on_connect(Status, Description)
            return
        if Connection.Name == "OpenMeteoHTTPS":
            if Status != 0:
                Domoticz.Error(f"Failed to connect to OpenMeteo API: {Description}")
                return
            url = (
                f"{API_PATH}?latitude={self.latitude}&longitude={self.longitude}"
                f"&current={CURRENT_VARS}&wind_speed_unit=ms"
            )
            Connection.Send({
                "Verb": "GET",
                "URL": url,
                "Headers": {
                    "Host": API_HOST,
                    "Accept": "application/json",
                    "User-Agent": "Domoticz-OpenMeteo-Plugin/1.0",
                    "Connection": "close",
                },
            })
            Domoticz.Debug("Weather data request sent")

    def onMessage(self, Connection, Data):
        if Connection.Name == "DomoticzPlanHTTP":
            self.planMgr.on_message(Data)
            return
        if Connection.Name == "OpenMeteoHTTPS":
            if not isinstance(Data, dict) or Data.get("Status") != "200":
                status = Data.get("Status", "unknown") if isinstance(Data, dict) else "unknown"
                Domoticz.Error(f"OpenMeteo API returned HTTP {status}")
                return
            raw = Data.get("Data", b"")
            try:
                obj = json.loads(raw if isinstance(raw, str) else raw.decode("utf-8"))
            except Exception as e:
                Domoticz.Error(f"Failed to parse OpenMeteo JSON: {e}")
                return
            self._process_weather(obj)

    def _process_weather(self, data):
        current = data.get("current")
        if not current:
            Domoticz.Error("No 'current' data in API response")
            return

        temp = current.get("temperature_2m", 0)
        hum = current.get("relative_humidity_2m", 0)
        apparent = current.get("apparent_temperature", 0)
        pressure = current.get("surface_pressure", 0)
        weather_code = current.get("weather_code", 0)
        wind_speed = current.get("wind_speed_10m", 0)
        wind_dir = current.get("wind_direction_10m", 0)
        wind_gust = current.get("wind_gusts_10m", 0)
        rain = current.get("rain", 0)
        cloud = current.get("cloud_cover", 0)
        visibility = current.get("visibility", 0)
        interval = current.get("interval", 900)
        current_time = current.get("time", "")

        Domoticz.Debug(f"Weather: {temp}°C, {hum}%, {pressure}hPa, wind {wind_speed}m/s, code {weather_code}")

        # Unit 1: Temp+Hum+Baro — sValue: "temp;hum;hum_status;baro;forecast"
        hum_stat = humidity_status(hum, temp)
        forecast = wmo_to_baro_forecast(weather_code)
        if UNIT_THB in Devices:
            Devices[UNIT_THB].Update(nValue=0, sValue=f"{temp};{hum};{hum_stat};{pressure};{forecast}")

        # Unit 2: Wind — sValue: "dir_deg;dir_text;speed*10;gust*10;temp;chill"
        dir_text = deg_to_compass(wind_dir)
        if UNIT_WIND in Devices:
            Devices[UNIT_WIND].Update(
                nValue=0,
                sValue=f"{wind_dir};{dir_text};{int(wind_speed * 10)};{int(wind_gust * 10)};{temp};{apparent}",
            )

        # Unit 3: Rain — sValue: "rate_mm_per_hour*100;total_mm"
        if current_time and current_time != self.last_rain_time:
            self.rain_total += rain
            self.last_rain_time = current_time
            Domoticz.Configuration({"rain_total": self.rain_total, "last_rain_time": self.last_rain_time})
        rain_rate = (rain * 3600 / interval) * 100 if interval > 0 else 0
        if UNIT_RAIN in Devices:
            Devices[UNIT_RAIN].Update(nValue=0, sValue=f"{rain_rate:.0f};{self.rain_total:.1f}")

        # Unit 4: Visibility (km)
        vis_km = visibility / 1000
        if UNIT_VISIBILITY in Devices:
            Devices[UNIT_VISIBILITY].Update(nValue=0, sValue=f"{vis_km:.1f}")

        # Unit 5: Cloud Cover (%)
        if UNIT_CLOUD in Devices:
            Devices[UNIT_CLOUD].Update(nValue=0, sValue=str(cloud))

        # Unit 6: Weather description
        weather_text = wmo_to_text(weather_code, self.language)
        if UNIT_WEATHER in Devices:
            Devices[UNIT_WEATHER].Update(nValue=0, sValue=weather_text)

        Domoticz.Log(f"Weather updated: {temp}°C, {hum}%, {pressure}hPa, {weather_text}")

    def onHeartbeat(self):
        self.heartbeat_count += 1
        if self.heartbeat_count >= self.beats_per_poll:
            self.heartbeat_count = 0
            self._poll_weather()

    def _poll_weather(self):
        if not self.latitude or not self.longitude:
            return
        if self.httpConn and (self.httpConn.Connected() or self.httpConn.Connecting()):
            Domoticz.Debug("Previous request still in progress, skipping")
            return
        self.httpConn = Domoticz.Connection(
            Name="OpenMeteoHTTPS", Transport="TCP/IP", Protocol="HTTPS",
            Address=API_HOST, Port="443",
        )
        self.httpConn.Connect()

    def onDisconnect(self, Connection):
        if Connection.Name == "DomoticzPlanHTTP":
            return
        Domoticz.Debug("Disconnected from OpenMeteo API")

    def onStop(self):
        Domoticz.Log("OpenMeteo plugin stopped")


global _plugin
_plugin = BasePlugin()


def onStart():
    global _plugin
    _plugin.onStart()


def onStop():
    global _plugin
    _plugin.onStop()


def onConnect(Connection, Status, Description):
    global _plugin
    _plugin.onConnect(Connection, Status, Description)


def onMessage(Connection, Data):
    global _plugin
    _plugin.onMessage(Connection, Data)


def onDisconnect(Connection):
    global _plugin
    _plugin.onDisconnect(Connection)


def onHeartbeat():
    global _plugin
    _plugin.onHeartbeat()


def DumpConfigToLog():
    for x in Parameters:
        if Parameters[x] != "":
            if x == "Password":
                Domoticz.Debug(f"'{x}':'***HIDDEN***'")
            else:
                Domoticz.Debug(f"'{x}':'{Parameters[x]}'")
    Domoticz.Debug(f"Device count: {len(Devices)}")
    for x in Devices:
        Domoticz.Debug(f"Device: {x} - {Devices[x]}")
        Domoticz.Debug(f"Device ID:       '{Devices[x].ID}'")
        Domoticz.Debug(f"Device Name:     '{Devices[x].Name}'")
        Domoticz.Debug(f"Device nValue:    {Devices[x].nValue}")
        Domoticz.Debug(f"Device sValue:   '{Devices[x].sValue}'")
        Domoticz.Debug(f"Device LastLevel: {Devices[x].LastLevel}")

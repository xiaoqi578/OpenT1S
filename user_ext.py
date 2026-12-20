# user_ext.py
# Device-side custom application logic for OpenT1S.
# Runs inside the SafeAPI sandbox; peripherals are initialized from hw_config.json.

import time

# ---------------------------------------------------------------------
# 1. Display Formatting & Hidden Metadata
# ---------------------------------------------------------------------

# Telemetry key -> (label, unit) for WebUI display
SENSOR_FORMATS = {
    "t":        ("T", "°C"),
    "humidity": ("RH", "%"),
    "pressure": ("P", "hPa"),
    "voc":      ("VOC", ""),
    "nox":      ("NOx", ""),
    "gas":      ("GAS", "Ω"),
    "co2":      ("CO2", "ppm"),
    "flow":     ("FLW", "L/min"),
    "v":        ("V", "V"),
    # Optional extensions:
    # "lux":      ("LUX", "lx"),
    # "motion":   ("PIR", ""),
    # "t_high":   ("PT100", "°C"),
}

# Internal metadata keys excluded from WebUI sensor readout
_HIDDEN_KEYS = {"mac", "seq", "sqi", "mac_sec", "temperature"}

# ---------------------------------------------------------------------
# 2. Runtime State
# ---------------------------------------------------------------------
api = None
temp_queue = []
alarm_active = False
_last_telemetry = {}

# ---------------------------------------------------------------------
# 3. Helpers
# ---------------------------------------------------------------------
def smooth_sensor_data(new_val):
    global temp_queue
    temp_queue.append(new_val)
    if len(temp_queue) > 5:
        temp_queue.pop(0)
    return sum(temp_queue) / len(temp_queue)

# ---------------------------------------------------------------------
# 4. Lifecycle Hooks
# ---------------------------------------------------------------------

def setup(safe_api):
    """Called once at boot after peripherals declared in hw_config.json are ready."""
    global api
    api = safe_api
    print("[User Plugin] Loaded; peripherals initialized from hw_config.json.")

    # Optional one-time provisioning (applied only when unconfigured):
    # api.set_wifi("Factory_5G", "password123")
    # api.set_uplink_type("aliyun")
    # api.set_aliyun("ProductKey", "DeviceName", "DeviceSecret")
    # api.set_report_mode("realtime")

    # Loop & uplink interval examples:
    # api.set_loop_interval(100)    # 10 Hz fast polling (for fast I/O)
    # api.set_loop_interval(500)    # 2 Hz (recommended for slow I2C sensors)
    # api.set_loop_interval(5000)   # 0.2 Hz low-rate polling
    # api.set_uplink_interval(60)   # Upstream report period in seconds


def loop():
    """Periodic task executed at the configured loop interval."""
    global alarm_active, _last_telemetry
    if api is None:
        return

    _last_telemetry = {}

    # --- A. Sensor Inputs ---

    # SHT20 temperature & humidity (I2C 0x40)
    sht = api.sensors.get("env_sht") or api.sensors.get("env_temp")
    if sht:
        temp, hum = sht.read()
        if temp is not None:
            _last_telemetry["t"] = smooth_sensor_data(temp)
        if hum is not None:
            _last_telemetry["humidity"] = hum

    # SGP41 VOC & NOx sensor (I2C 0x59)
    sgp = api.sensors.get("air_sgp") or api.sensors.get("air_quality")
    if sgp:
        voc, nox = sgp.read()
        if voc is not None:
            _last_telemetry["voc"] = voc
        if nox is not None:
            _last_telemetry["nox"] = nox

    # BME680 / BME690 environmental sensor (I2C 0x76)
    bme = api.sensors.get("env_bme") or api.sensors.get("bme680")
    if bme:
        b_t, b_h, b_p, b_gas = bme.read()
        # Fall back to BME680 temp/humidity only if SHT20 is not present
        if b_t is not None and "t" not in _last_telemetry:
            _last_telemetry["t"] = smooth_sensor_data(b_t)
        if b_h is not None and "humidity" not in _last_telemetry:
            _last_telemetry["humidity"] = b_h
        if b_p is not None:
            _last_telemetry["pressure"] = b_p
        if b_gas is not None:
            _last_telemetry["gas"] = b_gas

    # Optional sensors (declare in hw_config.json and uncomment to enable):
    # if "bme280" in api.sensors:
    #     t, h, p = api.sensors["bme280"].read()
    #     if t is not None: _last_telemetry["t"] = t
    #
    # if "lux_meter" in api.sensors:
    #     lux = api.sensors["lux_meter"].read()
    #     if lux is not None: _last_telemetry["lux"] = lux
    #
    # if "ccs811" in api.sensors:
    #     eco2, tvoc = api.sensors["ccs811"].read()
    #     if eco2: _last_telemetry["co2"] = eco2
    #
    # if "pt100" in api.sensors:
    #     t_pt = api.sensors["pt100"].read()
    #     if t_pt is not None: _last_telemetry["t_high"] = t_pt
    #
    # if "pir_motion" in api.sensors and api.sensors["pir_motion"].read():
    #     _last_telemetry["motion"] = 1
    #
    # if "tank_level_4_20ma" in api.sensors:
    #     level = api.sensors["tank_level_4_20ma"].read()
    #     if level is not None: _last_telemetry["level"] = level

    # --- B. Actuator State Readback ---

    if "main_relay" in api.actuators:
        _last_telemetry["relay"] = 1 if api.actuators["main_relay"].is_on() else 0

    # Optional actuators:
    # if "cooling_fan" in api.actuators:
    #     _last_telemetry["fan_speed"] = api.actuators["cooling_fan"].get_percent()
    #
    # if "water_valve" in api.actuators:
    #     _last_telemetry["valve"] = 1 if api.actuators["water_valve"].is_on() else 0

    # --- C. Local Interlock Logic ---

    current_temp = _last_telemetry.get("t", 0)
    pressure = _last_telemetry.get("pressure", 0)
    alarm_temp_limit = api.kv_get("alarm_temp_limit", default=45.0)

    if current_temp > alarm_temp_limit or pressure > 80:
        if not alarm_active:
            print("[User Plugin] Alarm interlock triggered.")
            alarm_active = True
            if "main_relay" in api.actuators:
                api.actuators["main_relay"].on()
            # if "cooling_fan" in api.actuators: api.actuators["cooling_fan"].set(100)
            # if "tower_light" in api.actuators: api.actuators["tower_light"].alarm()
            api.set_loop_interval(100)
            api.set_uplink_interval(1)
            api.set_sys_led(1)
    else:
        if alarm_active:
            print("[User Plugin] Alarm condition cleared.")
            alarm_active = False
            if "main_relay" in api.actuators:
                api.actuators["main_relay"].off()
            # if "cooling_fan" in api.actuators: api.actuators["cooling_fan"].set(0)
            # if "tower_light" in api.actuators: api.actuators["tower_light"].normal()
            api.set_loop_interval(1000)
            api.set_uplink_interval(60)
            api.set_sys_led(0)

    # Optional local OLED display:
    # if "local_oled" in api.displays:
    #     api.displays["local_oled"].clear()
    #     api.displays["local_oled"].show_text("T: {:.1f}C".format(current_temp), x=0, y=0)
    #     if alarm_active:
    #         api.displays["local_oled"].show_text("ALARM!", x=0, y=16)


def on_uart_data(raw_bytes):
    """UART receive hook: pass through hex by default or parse custom frames."""
    return {"uart_raw": raw_bytes.hex()}

    # Custom binary frame example:
    # if len(raw_bytes) >= 4 and raw_bytes[0] == 0x5A:
    #     temp = (raw_bytes[1] << 8 | raw_bytes[2]) / 100.0
    #     return {"t": temp}
    # return None


def provide_telemetry():
    """Return latest telemetry dictionary for bus/uplink reporting."""
    global _last_telemetry
    return _last_telemetry


def format_node_telemetry(mac, data):
    """Format node telemetry fields for the local WebUI table."""
    parts = []
    for key, val in data.items():
        if key in _HIDDEN_KEYS or val is None:
            continue
        label, unit = SENSOR_FORMATS.get(key, (key.upper(), ""))
        if isinstance(val, float):
            parts.append("{}:{:.1f}{}".format(label, val, unit))
        else:
            parts.append("{}:{}{}".format(label, val, unit))
    return " | ".join(parts) if parts else "N/A"


def format_cloud_props(mac, data):
    """Map node telemetry keys for upstream reporting."""
    from sys_context import SystemContext
    is_slave = (SystemContext().role == "SLAVE")

    sk = mac.replace(":", "_")
    props = {}
    for key, val in data.items():
        if key in _HIDDEN_KEYS or val is None:
            continue
        if is_slave:
            props[key] = val
        else:
            props[sk + "_" + key] = val
    return props


def on_http_mes_poll(method, payload):
    """Custom HTTP endpoint example for local MES polling."""
    global temp_queue, alarm_active
    avg_temp = sum(temp_queue) / len(temp_queue) if temp_queue else 25.0
    return {
        "mes_device_id": api.get_mac_address()[:8],
        "state": "ALARM" if alarm_active else "NORMAL",
        "process_val": {
            "temperature": round(avg_temp, 2)
        }
    }


def on_http_relay(method, payload):
    """REST endpoint for reading or toggling main_relay."""
    if method == "POST":
        state_str = payload.get("state", "0")
        state = int(state_str)
        if "main_relay" in api.actuators:
            api.actuators["main_relay"].set(state == 1)
            return {"status": "success", "relay_state": state}
        return {"status": "error", "message": "Relay not configured"}
    else:
        if "main_relay" in api.actuators:
            return {"status": "success", "relay_state": 1 if api.actuators["main_relay"].is_on() else 0}
        return {"status": "error", "message": "Relay not configured"}


def on_http_sensors(method, payload):
    """REST endpoint returning the latest telemetry snapshot."""
    global _last_telemetry, alarm_active
    return {
        "status": "success",
        "alarm_active": alarm_active,
        "telemetry": _last_telemetry
    }


def on_event(topic, payload):
    """Handle incoming control events from WebUI or upstream broker."""
    print(f"[User Plugin] Event received: topic={topic}, payload={payload}")

    if topic == "relay_ctrl":
        state = payload.get("state", 0)
        if "main_relay" in api.actuators:
            api.actuators["main_relay"].set(state == 1)
            print(f"[User Plugin] Relay set -> {state}")
            return {"status": "success", "relay": state}
        else:
            return {"status": "error", "message": "main_relay not found in hardware manifest"}

    elif topic == "force_reboot":
        api.soft_reboot()
        return {"status": "rebooting"}

    return {"status": "ignored"}

# user_ext.py — 客户自定义高可靠拓展脚本
# 职责: 边缘逻辑控制、协议解析、传感器降噪、本地紧急闭环以及定制 HTTP API。
# 提示: 本文件运行于 SafeAPI 沙箱中，硬件已全量托管给 hw_config.json 自动初始化。

import time

# =====================================================================
# 第一部分：全局配置区 (客户根据业务自由编辑)
# =====================================================================

# 物理量展示排版字典 (键名映射: (专业缩写, 单位))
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
    # 扩展库参考:
    # "lux":      ("LUX", "lx"),
    # "motion":   ("PIR", ""),
    # "t_high":   ("PT100", "°C"),
}
# 永远不在 WebUI 物理量中显示的底层元数据
_HIDDEN_KEYS = {"mac", "seq", "sqi", "mac_sec", "temperature"}

# =====================================================================
# 第二部分：系统状态缓存
# =====================================================================
api = None
temp_queue = []          # 温度平滑队列
alarm_active = False
_last_telemetry = {}     # 最新遥测快照

# =====================================================================
# 第三部分：辅助函数库
# =====================================================================
def smooth_sensor_data(new_val):
    global temp_queue
    temp_queue.append(new_val)
    if len(temp_queue) > 5:
        temp_queue.pop(0)
    return sum(temp_queue) / len(temp_queue)

# =====================================================================
# 第四部分：核心业务生命周期钩子 (框架回调)
# =====================================================================

def setup(safe_api):
    """【启动钩子】业务逻辑初始化（硬件已全量托管给 hw_config.json）"""
    global api
    api = safe_api
    print("[User Plugin] 业务逻辑载入，硬件外设已由内核依据蓝图就绪。")
    
    # ── 网络与云端配置 (仅在设备为空时一次性播种) ──
    # api.set_wifi("Factory_5G", "password123")
    # api.set_uplink_type("aliyun")
    # api.set_aliyun("ProductKey", "DeviceName", "DeviceSecret")
    # api.set_report_mode("realtime")

    # ══════════════════════════════════════════════════
    # 节拍与上报频率配置
    # ══════════════════════════════════════════════════
    # api.set_loop_interval(100)       # 提速至 10Hz（快速联动模式）
    # api.set_loop_interval(50)        # 极速 20Hz（软实时天花板）
    # api.set_loop_interval(5000)      # 慢速 0.2Hz（节能模式）
    # api.set_uplink_interval(60)      # 云端上报周期（秒）

def loop():
    """【主循环钩子】动态节拍周期任务"""
    global alarm_active, _last_telemetry
    if api is None:
        return

    _last_telemetry = {}

    # ══════════════════════════════════════════════════
    # A 区：采集输入 (传感器即插即用池)
    # ══════════════════════════════════════════════════

    # A1. SHT20 温湿度传感器 (0x40)
    sht = api.sensors.get("env_sht") or api.sensors.get("env_temp")
    if sht:
        temp, hum = sht.read()
        if temp is not None:
            _last_telemetry["t"] = smooth_sensor_data(temp)
        if hum is not None:
            _last_telemetry["humidity"] = hum

    # A2. SGP41 室内空气质量双气体 (VOC & NOx 0x59)
    sgp = api.sensors.get("air_sgp") or api.sensors.get("air_quality")
    if sgp:
        voc, nox = sgp.read()
        if voc is not None:
            _last_telemetry["voc"] = voc
        if nox is not None:
            _last_telemetry["nox"] = nox

    # A3. BME680 / BME690 四合一环境传感器 (0x76)
    bme = api.sensors.get("env_bme") or api.sensors.get("bme680")
    if bme:
        b_t, b_h, b_p, b_gas = bme.read()
        # 若未插入 SHT20，温湿度由 BME680 供给；否则优先保留高精度 SHT20
        if b_t is not None and "t" not in _last_telemetry:
            _last_telemetry["t"] = smooth_sensor_data(b_t)
        if b_h is not None and "humidity" not in _last_telemetry:
            _last_telemetry["humidity"] = b_h
        if b_p is not None:
            _last_telemetry["pressure"] = b_p
        if b_gas is not None:
            _last_telemetry["gas"] = b_gas

    # A4. 扩展传感器 (需要在 hw_config.json 声明后解开注释即可启用)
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

    # ══════════════════════════════════════════════════
    # B 区：控制输出 (执行器)
    # ══════════════════════════════════════════════════

    # B1. 上报继电器状态 (供云端/WebUI 可视化)
    if "main_relay" in api.actuators:
        _last_telemetry["relay"] = 1 if api.actuators["main_relay"].is_on() else 0

    # B2. 扩展执行器 (解开注释即可启用)
    # if "cooling_fan" in api.actuators:
    #     _last_telemetry["fan_speed"] = api.actuators["cooling_fan"].get_percent()
    #
    # if "tower_light" in api.actuators:
    #     pass  # 报警塔状态由 C 区联动决策驱动
    #
    # if "modbus_ctrl" in api.actuators:
    #     pass  # Modbus 写操作由 C 区联动决策驱动
    #
    # if "water_valve" in api.actuators:
    #     _last_telemetry["valve"] = 1 if api.actuators["water_valve"].is_on() else 0
    #
    # if "stepper_valve" in api.actuators:
    #     pass  # 步进电机脉冲控制由 C 区联动驱动

    # ══════════════════════════════════════════════════
    # C 区：边缘联动决策 (大脑)
    # ══════════════════════════════════════════════════

    current_temp = _last_telemetry.get("t", 0)
    pressure = _last_telemetry.get("pressure", 0)
    alarm_temp_limit = api.kv_get("alarm_temp_limit", default=45.0)
    
    # C1. 超温/超压紧急联动
    if current_temp > alarm_temp_limit or pressure > 80:
        if not alarm_active:
            print("[User Plugin 🔥 紧急联动触发]")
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
            print("[User Plugin 🟢 紧急工况解除]")
            alarm_active = False
            if "main_relay" in api.actuators: 
                api.actuators["main_relay"].off()
            # if "cooling_fan" in api.actuators: api.actuators["cooling_fan"].set(0)
            # if "tower_light" in api.actuators: api.actuators["tower_light"].normal()
            api.set_loop_interval(1000)
            api.set_uplink_interval(60)
            api.set_sys_led(0)

    # C2. 纯软件网络指示灯 (如果 hw_config.json 分配了指示灯脚)
    # if "net_led" in api.actuators:
    #     is_linked = (api.get_t1s_sqi() > 0) if api.get_t1s_role() == "slave" else (len(api.get_active_nodes()) > 0)
    #     api.actuators["net_led"].set(1 if is_linked else 0)
    
    # C3. 边缘计算断网可视屏 (I2C/SPI OLED)
    # if "local_oled" in api.displays:
    #     api.displays["local_oled"].clear()
    #     api.displays["local_oled"].show_text("T: {:.1f}C".format(current_temp), x=0, y=0)
    #     if alarm_active:
    #         api.displays["local_oled"].show_text("ALARM!", x=0, y=16)

def on_uart_data(raw_bytes):
    """【串口数据回调钩子】在此处决定是透传还是解析私有协议"""
    # 模式 A: 纯透传 (默认)
    return {"uart_raw": raw_bytes.hex()}
    
    # 模式 B: 私有协议解析示例
    # if len(raw_bytes) >= 4 and raw_bytes[0] == 0x5A:
    #     temp = (raw_bytes[1] << 8 | raw_bytes[2]) / 100.0
    #     return {"t": temp}
    # return None

def provide_telemetry():
    """【数据上报钩子】返回需要发给网关的字典快照"""
    global _last_telemetry
    return _last_telemetry

def format_node_telemetry(mac, data):
    """【WebUI 渲染钩子】实现 Data-Driven 自动排版"""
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
    """【云端映射钩子】"""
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
    """【API 劫持钩子】对接本地 MES 系统"""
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
    """【微服务 REST API】处理继电器直接控制"""
    if method == "POST":
        # 支持 ?state=1 也能支持 JSON {"state": 1}
        state_str = payload.get("state", "0")
        state = int(state_str)
        if "main_relay" in api.actuators:
            api.actuators["main_relay"].set(state == 1)
            return {"status": "success", "relay_state": state}
        return {"status": "error", "message": "Relay not configured"}
    else:
        # GET 请求返回状态
        if "main_relay" in api.actuators:
            return {"status": "success", "relay_state": 1 if api.actuators["main_relay"].is_on() else 0}
        return {"status": "error", "message": "Relay not configured"}

def on_http_sensors(method, payload):
    """【微服务 REST API】获取实时传感器快照"""
    global _last_telemetry, alarm_active
    return {
        "status": "success",
        "alarm_active": alarm_active,
        "telemetry": _last_telemetry
    }

def on_event(topic, payload):
    """【外部事件回调钩子】处理来自云端或 WebUI 的下发指令"""
    print(f"[User Plugin ⚡] 收到外部事件: topic={topic}, payload={payload}")
    
    if topic == "relay_ctrl":
        state = payload.get("state", 0)
        if "main_relay" in api.actuators:
            api.actuators["main_relay"].set(state == 1)
            print(f"   ↳ 执行成功: 继电器状态 -> {state}")
            return {"status": "success", "relay": state}
        else:
            return {"status": "error", "message": "main_relay not found in hardware manifest"}
            
    elif topic == "force_reboot":
        api.soft_reboot()
        return {"status": "rebooting"}
        
    return {"status": "ignored"}

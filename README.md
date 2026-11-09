# OpenT1S — 工业级单对线以太网 (10BASE-T1S) 核心模组

<p align="center">
  <img src="images/opent1s_finger_scale.png" alt="OpenT1S Core Module on Fingertip" width="480">
</p>

<p align="center">
  <b>一根双绞线，串联一切。基于 IEEE 802.3cg 10BASE-T1S 标准的工业物联网核心模组与开源应用层框架。</b><br>
  <i>Zero Switches · Zero Wiring Anxiety · Deterministic PLCA Latency · True IP to the Edge</i>
</p>

---

## 目录
- [一、 项目概述](#一-项目概述)
- [二、 核心卖点与技术优势](#二-核心卖点与技术优势)
- [三、 开源应用层与 OTA 架构 (重点)](#三-开源应用层与-ota-架构-重点)
- [四、 硬件规格与引脚定义](#四-硬件规格与引脚定义)
- [五、 快速开始与二次开发](#五-快速开始与二次开发)
- [六、 开源许可证](#六-开源许可证)

---

## 一、 项目概述

**OpenT1S** 旨在解决工业自动化与现场物联网长期面临的“布线繁琐、传统现场总线无原生 IP、工业交换机臃肿昂贵”的核心痛点。

本项目基于 **IEEE 802.3cg 10BASE-T1S (Single Pair Ethernet - SPE)** 汽车与工业以太网物理层标准，核心模组板载 **Microchip LAN8671** 工业级 PHY 与 **ESP32-PICO-V3-02** 双核微处理器，通过标准 J501 36-Pin 高速板对板连接器输出 50MHz RMII 接口。

<p align="center">
  <img src="images/opent1s_multidrop_topology.png" alt="OpenT1S Multidrop Topology" width="720">
</p>

---

## 二、 核心卖点与技术优势

### 1. 单对双绞线菊花链拓扑 (Multidrop — 彻底告别交换机)
传统的 100BASE-TX 以太网采用点对点星型拓扑，在长距离产线布设 8 个传感器需要布置 8 根粗壮的 Cat5e 网线及昂贵的 DIN 导轨交换机。  
**OpenT1S 仅需一根普通的双绞线（2 根铜芯）**，即可像“串糖葫芦”一样串联最多 **8 个智能节点**（1 Master + 7 Slaves），最大总线长度 **25 米**，节省超过 70% 的现场综合布线与设备成本。

### 2. 确定性零碰撞通信 (PLCA — 物理层防碰撞仲裁)
传统以太网在总线繁忙时会发生 CSMA/CD 碰撞丢包。OpenT1S 遵循 IEEE 802.3cg 标准中的 **PLCA (Physical Layer Collision Avoidance)** 机制，由硬件时钟轮询分配独占发送时隙（Transmit Opportunity）。即使所有节点同时满负载发送，**碰撞率在物理层恒为 0%**，提供微秒级的确定性实时延迟。

### 3. 数据与电力同传 (PoDL — Power over Data Line)
通过载波滤波与差分耦合网络，**同一根双绞线在传输 10 Mbps 数据的同时，并行承载 DC 9V~36V 宽压母线供电**，现场传感器节点无需单独外接笨重电源线。

### 4. True IP to the Edge (边缘独立云端直连)
区别于 Modbus/RS-485 和 CAN 总线需要中间网关进行协议解包与重组，OpenT1S 总线上的**每一个从节点都是原生的独立 IP 设备**。每个节点拥有独立的 MAC、静态/动态 IP，并内置 TLS 1.2 加密引擎与 MQTT 栈，可独立与云平台（AWS / 阿里云 / 私有云）建立端到端安全连接。

<p align="center">
  <img src="images/opent1s_module_macro.jpeg" alt="OpenT1S Module Macro" width="560">
</p>

---

## 三、 开源应用层与 OTA 架构 (重点)

为了让开发者彻底告别繁琐的底层 C 语言交叉编译环境与烧录器变砖风险，OpenT1S 将**底层实时驱动栈与应用层二次开发全面解耦**。

底层由 C/LwIP 固化在固件内核中；**本仓库开源的核心应用层组件全部采用 Python 脚本编写，支持自由修改、二次开发与全生命周期的无线/总线 OTA 热更新**：

```
OpenT1S 开源应用层组件
├── hw_config.json      # 硬件声明蓝图 (Hardware Manifest)
├── user_ext.py         # 用户自定义业务沙箱 (SafeAPI Sandbox)
├── sensor_lib.py       # 工业传感器驱动库 (Sensor Abstraction)
└── actuator_lib.py     # 工业执行器驱动库 (Actuator Abstraction)
```

<p align="center">
  <img src="images/opent1s_schematic.jpeg" alt="OpenT1S Hardware Architecture" width="600">
</p>

### 1. `hw_config.json` — 声明式硬件蓝图
采用 JSON 格式声明式描述外设接口。内核启动时自动解析并托管防呆校验，杜绝引脚重复冲突：
- 声明式映射系统指示灯、通用 GPIO。
- 声明式定义 I2C 总线（SDA/SCL/频率）与 UART 串口（TX/RX/波特率）。
- 声明式挂载传感器（如 SHT20、SGP41、BME680、Modbus 仪表）及执行器（如 Relay 继电器）。

### 2. `user_ext.py` — 客户自定义高可靠业务沙箱
这是用户的核心业务逻辑所在。运行于内核的 `SafeAPI` 保护沙箱中，具备以下企业级能力：
- **传感器数据滤波与平滑**：内置移动滑动窗口滤波，滤除工业现场毛刺噪声。
- **本地紧急闭环控制**：在网络偶发波动或脱机状态下，从节点可依据本地阈值自动触发继电器关断或报警，无需依赖云端指令。
- **物理量展示排版与映射**：自由配置 WebUI 监控面板与遥测包的单位（如 `°C`, `%RH`, `ppm`, `hPa`）。
- **异常隔离机制**：即使用户在 `user_ext.py` 中写了死循环或未捕获的语法异常，沙箱防护协程会自动拦截并打印异常追踪，**绝不引发底层网络栈宕机或设备变砖**。

### 3. `sensor_lib.py` — 工业传感器标准化抽象库
封装了常用的工业 I2C / 模拟量传感器驱动，提供统一的 `read_processed()` 接口，内置 CRC 校验与重试容错机制：
- SHT20 / SHT30 温湿度传感器
- SGP40 / SGP41 室内空气品质与 VOC/NOx 气体传感器
- BME680 / BME280 环境温湿度、气压与气体阻抗检测
- 工业 Modbus-RTU 仪表传感器抽象

### 4. `actuator_lib.py` — 工业执行器标准化控制库
提供对现场继电器、电磁阀、PWM 调光、伺服机构的高可靠控制：
- 内置防触点反跳（Debounce）安全计时器。
- 支持低电平/高电平有效极性反转配置。
- 支持多路互锁与定时脉冲自动复位（Watchdog Auto-Off）。

### 5. 支持 OTA 热更新与热重载
上述 4 个文件支持通过总线或 Wi-Fi 进行 OTA 升级：
- 无需重新烧录全量固件（Flash Firmware）。
- 通过 HTTP API 或专用管理终端将修改后的 `.py` 或 `.json` 文件推送到设备文件系统。
- 触发软重载（Soft Reload）或轻量复位后，新业务逻辑在 500ms 内即刻热生效。

---

## 四、 硬件规格与引脚定义

| 参数类别 | 规格指标 | 说明 |
| :--- | :--- | :--- |
| **物理层 PHY** | Microchip LAN8671C2T-E/U3B | AEC-Q100 Grade 1 汽车级 / 工业级芯片 |
| **主控核心** | ESP32-PICO-V3-02 | 双核 Xtensa 240MHz, 8MB Flash, 2MB PSRAM |
| **物理标准** | IEEE 802.3cg 10BASE-T1S | 10 Mbps 线速，单对双绞线 (SPE) |
| **拓扑结构** | Multidrop 菊花链总线 | 最多支持 8 个节点，总线长度 $\le 25\text{ m}$ |
| **介质仲裁** | PLCA (物理层防碰撞) | 零碰撞、确定性轮询时隙 |
| **供电方式** | PoDL 9V~36V 宽压 / +3.3V 直供 | 单对铜线并行动力与数据传输 |
| **对外部物理接口** | 36-Pin 高速板对板连接器 (J501) | 标准 50MHz RMII、PTP 时间戳、控制引脚 |
| **工作温度** | -40°C ~ +85°C 工业级宽温 | 适用于严苛工业现场与车载机载环境 |

---

## 五、 快速开始与二次开发

### 1. 修改硬件蓝图 (`hw_config.json`)
若要接入一个新的 I2C 温湿度传感器和一个继电器，只需在 `hw_config.json` 声明：
```json
{
  "i2c": {
    "i2c_1": { "id": 1, "sda": 32, "scl": 33, "freq": 100000 }
  },
  "sensors": {
    "env_temp": { "type": "SHT20", "bus": "i2c_1", "addr": "0x40" }
  },
  "actuators": {
    "main_relay": { "type": "Relay", "pin": 4, "active_low": true }
  }
}
```

### 2. 在业务沙箱中编写控制逻辑 (`user_ext.py`)
在 `user_ext.py` 中编写您的边缘自动化逻辑（例如超温自动切断继电器）：
```python
def on_telemetry(data, api):
    # 获取经过平滑滤波的温度值
    temp = data.get("t")
    if temp is not None:
        if temp > 65.0:
            # 超温本地紧急联动保护（微秒级响应）
            api.set_actuator("main_relay", True)
            api.log_warn("High temperature detected! Relay activated.")
        else:
            api.set_actuator("main_relay", False)
```

### 3. OTA 部署到设备
使用配套部署脚本或 RESTful API 即可完成单节点或总线全网节点的热推：
```bash
# 示例：通过 Master 网关向 Node 1 热推最新的业务扩展逻辑
curl -X POST -F "file=@user_ext.py" http://192.168.100.1/api/ota/upload?node=1
```

---

## 六、 开源许可证

本项目核心应用层与驱动库基于 **[MIT License](LICENSE)** 开源，允许商业应用、自由修改与分发。

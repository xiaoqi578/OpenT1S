# OpenT1S — Industrial Single-Pair Ethernet (10BASE-T1S) Core Module

<p align="center">
  <img src="images/opent1s_finger_scale.png" alt="OpenT1S Core Module on Fingertip" width="460">
</p>

<p align="center">
  <b>One twisted pair connects everything. Open-source application layer and OTA extensibility framework for IEEE 802.3cg 10BASE-T1S industrial edge computing.</b><br>
  <i>Zero Switches · Zero Wiring Anxiety · Deterministic PLCA Latency · True IP to the Edge</i>
</p>

---

## Table of Contents
- [1. Overview](#1-overview)
- [2. Key Highlights](#2-key-highlights)
- [3. Castellated Holes (Stamp Holes) Pinout & Functional Wiring Guide](#3-castellated-holes-stamp-holes-pinout--functional-wiring-guide)
- [4. Open Application Architecture & OTA Extensibility](#4-open-application-architecture--ota-extensibility)
- [5. Quick Start: Developing Your Custom Logic](#5-quick-start-developing-your-custom-logic)
- [6. License & Patent Protection](#6-license--patent-protection)

---

## 1. Overview

**OpenT1S** is an industrial-grade **Single-Pair Ethernet (SPE)** core module built upon the **IEEE 802.3cg 10BASE-T1S** standard. It addresses long-standing challenges in industrial automation, building management, and robotics: heavy wiring bundles, bulky multi-port Ethernet switches, and legacy non-IP fieldbuses.

Packaged in an ultra-compact castellated solder-pad (stamp hole) form factor, OpenT1S provides native Ethernet connectivity, deterministic microsecond latency, and simultaneous Power-over-Data-Line (PoDL) over **just two copper wires**.

<p align="center">
  <img src="images/opent1s_multidrop_topology.png" alt="OpenT1S Multidrop Topology" width="700">
</p>

---

## 2. Key Highlights

### 🔗 Multidrop Daisy-Chaining (Eliminate All Switches)
Traditional Ethernet (100BASE-TX) requires a point-to-point star topology, forcing every sensor node to run separate Cat5e cables back to a centralized DIN-rail switch.  
OpenT1S connects up to **8 edge nodes** along a **single 25-meter twisted pair** in a daisy-chain bus topology. **Zero Ethernet switches, zero routers required**.

### ⏱️ Deterministic Zero-Collision Communication (PLCA)
Traditional CSMA/CD Ethernet suffers from packet collisions under heavy traffic. OpenT1S implements hardware **PLCA (Physical Layer Collision Avoidance)** defined in IEEE 802.3cg. Dedicated transmit opportunity (TO) time slots rotate deterministically among nodes. Packet collisions are physically impossible, ensuring guaranteed microsecond delivery even at 100% bus utilization.

### ⚡ Data + Power on Two Wires (PoDL)
The same single twisted pair carries both **10 Mbps full-duplex Ethernet data** and **DC 9V–36V power**. Downstream sensor nodes draw power directly from the communication bus, completely removing the need for separate power supplies.

### ☁️ True IP to the Edge
Every node on the bus is a native IPv4/IPv6 host with its own MAC and private IP address. Edge sensors establish direct, end-to-end **TLS 1.2 encrypted MQTT / HTTP sockets** to cloud platforms (AWS, Azure, Alibaba Cloud, or private brokers) without requiring protocol-translating gateways.

<p align="center">
  <img src="images/opent1s_module_macro.jpeg" alt="OpenT1S Core Module Macro" width="520">
</p>

---

## 3. Castellated Holes (Stamp Holes) Pinout & Functional Wiring Guide

Rather than presenting an abstract pin list, this section guides hardware engineers and system integrators on how each peripheral signal group maps to real-world industrial sensing, actuation, and bus integration.

```
       ┌────────────────────────────────────────────────────────┐
       │                 OpenT1S Core Module                    │
       │                   [Stamp Holes]                        │
       │                                                        │
       │  [J4 - Fieldbus / Power / Control]                     │
       │   Pin  1: PODL-   ──── Single-Pair Bus (Data - / Pwr -)│
       │   Pin  2: PODL+   ──── Single-Pair Bus (Data + / Pwr +)│
       │   Pin  3: V+      ──── 9V-36V PoDL High-Voltage Rail   │
       │   Pin  4: GND     ──── System Ground Reference         │
       │   Pin  5: IO20    ──── Bus Link & Activity LED         │
       │   Pin  6: IO4     ──── Primary Relay / Actuator Output │
       │   Pin  7: IO2     ──── General Purpose I/O / Bootstrap │
       │   Pin  8: IO15    ──── High-Speed Digital I/O          │
       │   Pin  9: IO13    ──── Auxiliary UART1 TX (Modbus RTU) │
       │   Pin 10: IO12    ──── General Purpose Digital I/O     │
       │   Pin 11: IO14    ──── Auxiliary UART1 RX (Modbus RTU) │
       │   Pin 12: VDD     ──── 3.3V Core Power Rail            │
       │                                                        │
       │  [J5 - Sensor Bus / Analog Front-End]                  │
       │   Pin  1: VDD     ──── 3.3V Sensor Power Supply        │
       │   Pin  2: GND     ──── Analog / Digital Ground Plane   │
       │   Pin  3: IO5     ──── SPI CS / Digital Control Output │
       │   Pin  4: IO32    ──── I2C Master Bus SDA              │
       │   Pin  5: IO33    ──── I2C Master Bus SCL              │
       │   Pin  6: I34     ──── Analog In (0-10V / 4-20mA ADC)  │
       │   Pin  7: I35     ──── Analog In (Precision Temp/Volt) │
       │   Pin  8: I39     ──── Analog Front-End Input (VN)     │
       │   Pin  9: I38     ──── Sensor Analog Input             │
       │   Pin 10: I37     ──── Sensor Analog Input             │
       │   Pin 11: I36     ──── Analog Front-End Input (VP)     │
       │   Pin 12: GND     ──── Power Return Ground             │
       └────────────────────────────────────────────────────────┘
```

### 1. Fieldbus & PoDL Power Channel (J4 Pin 1–4)
* **`PODL+` (Pin 2) & `PODL-` (Pin 1)**:  
  **Application**: Direct connection to the 10BASE-T1S industrial twisted pair cable.  
  **Design Note**: Carries both the 10 Mbps differential DME RF signal and DC power. On carrier baseboards, route as a tightly coupled 100Ω differential pair through a standard IEEE 802.3cg PoDL coupling inductor and DC-blocking capacitors.
* **`V+` (Pin 3)**:  
  **Application**: Wide-input DC bus voltage (9V to 36V).  
  **Design Note**: Connect to the cathode of the power-separation inductor. Feeds onboard or carrier DC-DC buck converters to generate local 3.3V rails for slave nodes, or serves as the power injection point on master nodes.
* **`GND` (Pin 4)**: Primary power return and RF reference plane.

### 2. High-Precision Analog Front-End (J5 Pin 6–11)
* **`I34` (Pin 6), `I35` (Pin 7), `I36` (Pin 11), `I37` (Pin 10), `I38` (Pin 9), `I39` (Pin 8)**:  
  **Application**: Direct interface for industrial analog transducers:
  - **4–20 mA Current Loops**: Terminate with a precision 150Ω/250Ω resistor to ground.
  - **0–10 V / 0–5 V Process Signals**: Route through a precision thin-film resistor divider.
  - **NTC Thermistors / PT100 Bridges**: Connect to ratiometric excitation networks.  
  **Design Note**: These pins are hardware-restricted input-only channels on the low-noise ADC1 block. They eliminate digital crosstalk and guarantee maximum signal-to-noise ratio (SNR) during sampling.

### 3. Digital Sensor Cluster Bus (J5 Pin 4–5)
* **`IO32 (SDA)` (Pin 4) & `IO33 (SCL)` (Pin 5)**:  
  **Application**: Primary high-speed I2C sensor bus.  
  **Usage**: Designed to multi-drop industrial digital sensors, such as:
  - `SHT20 / SHT30 / SHT40`: Temperature and relative humidity.
  - `SGP40 / SGP41`: MOx-based VOC / NOx indoor air quality tracking.
  - `BME680 / BME280`: Barometric pressure, humidity, and gas resistance.  
  **Design Note**: Carrier boards should provide 2.2kΩ–4.7kΩ pull-up resistors to the 3.3V rail. Managed automatically by `hw_config.json`.

### 4. Industrial Telemetry & Instrument Port (J4 Pin 9 & 11)
* **`IO13 (TX)` (Pin 9) & `IO14 (RX)` (Pin 11)**:  
  **Application**: Secondary hardware UART channel.  
  **Usage**: Connect directly to an onboard RS-485 transceiver (such as MAX13487 or SP3485) to poll legacy Modbus-RTU energy meters, ultrasonic flow meters, or motor drives. Enables seamless Modbus-to-Ethernet bridging without overhead on the main application.

### 5. Industrial Actuation & Control (J4 Pin 5, 6, 7, 8, 10 & J5 Pin 3)
* **`IO4 (Relay / Actuator)` (J4 Pin 6)**:  
  **Application**: Dedicated control output for power switching. Connects to optocoupler-isolated relays, solid-state relays (SSRs), or solenoid drivers. Managed by `actuator_lib.py` with automatic anti-bounce timers.
* **`IO20 (Link LED)` (J4 Pin 5)**:  
  **Application**: Hardware network status indicator. Drives an active-low LED showing T1S bus connection, PLCA beacon synchronization, and packet traffic.
* **`IO2`, `IO5`, `IO12`, `IO15`**:  
  **Application**: Versatile high-speed GPIOs for optoisolated limit switches, emergency stop inputs, PWM fan speed control, or optical encoder counters.

### 6. System Power & Diagnostics
* **`VDD` (3.3V)**: High-cleanliness 3.3V system power supply rail.
* **Dedicated Programming Header (J3)**: Breaks out `U0_TXD`, `U0_RXD`, `IO0`, and `EN` for factory flashing, automated REPL testing, and mpremote firmware recovery.

---

## 4. Open Application Architecture & OTA Extensibility

To eliminate complex cross-compilation toolchains and avoid bricking devices in production, OpenT1S decouples the low-level real-time networking engine from high-level user business logic:

```
OpenT1S Application Framework
├── hw_config.json      # Declarative Hardware Manifest
├── user_ext.py         # Sandboxed Edge Business Logic
├── sensor_lib.py       # Industrial Sensor Drivers
└── actuator_lib.py     # Industrial Actuator Drivers
```

### 1. Declarative Hardware Manifest (`hw_config.json`)
Allows edge hardware definition without touching Python or C code. The core system parses this manifest at boot and prevents pin contention:
- Declare I2C buses, UART interfaces, ADC channels, and GPIOs.
- Register sensors (e.g., SHT20, SGP41, BME680, Modbus meters) with their bus IDs and addresses.
- Define actuator drive modes (active-low vs. active-high) and safety watchdogs.

### 2. High-Reliability Edge Sandbox (`user_ext.py`)
All customer application code runs inside a protected `SafeAPI` sandbox:
- **Local Closed-Loop Control**: Executes emergency shutdown and safety interlocking instantly on the edge node, without waiting for round-trip cloud commands.
- **Signal Filtering & Conditioning**: Built-in sliding-window filters eliminate industrial spike noise before sending telemetry.
- **Fail-Safe Crash Guard**: Even if user code encounters an unhandled exception or an infinite loop, the sandbox intercepts the fault, logs the traceback, and ensures **the underlying LwIP network stack and T1S bus remain 100% operational**.

### 3. Drivers (`sensor_lib.py` & `actuator_lib.py`)
Provides production-tested abstractions for industrial sensing and relay/PWM actuation with built-in CRC checking and contact debounce protection.

### 4. Over-The-Air (OTA) Hot-Reloading
All four files can be dynamically pushed to nodes over the T1S bus or Wi-Fi uplink. Updates take effect within 500 ms without full-flash reflashing or device reboot.

---

## 5. Quick Start: Developing Your Custom Logic

### Step 1: Configure Your Hardware Manifest (`hw_config.json`)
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

### Step 2: Implement Real-Time Closed-Loop Logic (`user_ext.py`)
```python
def on_telemetry(data, api):
    """Triggered every time sensors are sampled."""
    temperature = data.get("t")
    if temperature is not None:
        if temperature > 65.0:
            # Emergency local shutdown (<1 ms response)
            api.set_actuator("main_relay", True)
            api.log_warn("Over-temperature condition! Relay triggered.")
        else:
            api.set_actuator("main_relay", False)
```

### Step 3: Deploy via OTA
Push the updated Python script to any node via the REST API:
```bash
curl -X POST -F "file=@user_ext.py" http://192.168.100.1/api/ota/upload?node=1
```

---

## 6. License & Patent Protection

This project's application layer, hardware manifest, and driver libraries are licensed under the **[Apache License 2.0](LICENSE)**.

### Why Apache 2.0?
- **Mutual Patent Protection**: Includes explicit patent grant and retaliation clauses (Section 3). Any entity that uses this codebase and subsequently initiates patent litigation regarding this work will automatically forfeit their license.
- **Commercial Friendly with Attribution**: Commercial entities may freely use, integrate, and extend these application drivers in commercial industrial systems, provided the original copyright notice and license attribution are preserved.
- **Hardware Protection**: OpenT1S module hardware layouts and physical implementations are protected under proprietary industrial design rights.

---

**© 2026 OpenT1S Contributors. Built for industrial-grade resilience.**

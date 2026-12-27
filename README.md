# OpenT1S — 10BASE-T1S + PoDL + Wi-Fi Edge Node

Switchless 10 Mbps Ethernet & 24–48V power over a single twisted pair, with local Wi-Fi console and hot-reloadable MicroPython.

This repository contains the open-source device-side application framework for **OpenT1S** from [KeeTion](https://keetion.com). The four files (`hw_config.json`, `user_ext.py`, `sensor_lib.py`, and `actuator_lib.py`) can be updated over the air (OTA) directly onto OpenT1S nodes without reflashing the base firmware or rebooting the bus.

![OpenT1S Hardware Unit](images/opent1s-unit-hero.jpeg)

## Overview

- **10 Mbps over 2 wires (IEEE 802.3cg 10BASE-T1S):** Shared multidrop half-duplex bus with PLCA (Physical Layer Collision Avoidance). Up to 8 nodes on a standard 25 m single twisted pair, with no Ethernet switch required.
- **Verified delivery:** Bench-tested across 11 continuous runs (5.8 hours, 37,448 telemetry samples) with 0% application-layer packet loss.
- **Dynamic sampling:** Configurable `1–10 Hz` telemetry sync across nodes (slow I2C sensors are typically best run at `1–2 Hz`).
- **Offline Studio & 3-layer diagnostics:** Built-in local web console for topology inspection, OTA hot-reload, and PHY / link / stack diagnostics—no cloud account required.
- **Gated AI MCP:** Optional local Model Context Protocol endpoint with a 3-state access gate (`Full` / `Read-Only` / `Disabled`).

![OpenT1S Two-Node 10BASE-T1S Bench Test](images/opent1s-unit-2node-test.jpeg)

*Two OpenT1S units communicating over a single unshielded twisted pair during continuous bench testing.*

## Hot-Reloadable Files

```text
OpenT1S/
├── hw_config.json                 # Hardware manifest: I2C, UART, ADC, sensors, actuators
├── user_ext.py                    # Sandboxed edge logic (setup, loop, HTTP hooks, events)
├── sensor_lib.py                  # Sensor drivers (SHT20, SGP41, BME680/690, BH1750, Modbus, ADC, 1-Wire)
├── actuator_lib.py                # Actuator drivers (Relay, Solenoid, TowerLight, PWMFan, Stepper, ModbusWriter)
└── docs/
    └── 10BASE-T1S_Field_Notes.md  # Wiring, 100 ohm termination, PLCA, and RS-485 migration notes
```

### 1. Hardware Manifest (`hw_config.json`)
Declares peripherals, bus pins, sensor addresses, and actuator defaults so the firmware initializes and validates hardware at boot without changing Python code.

### 2. Edge Logic (`user_ext.py`)
Runs inside the `SafeAPI` sandbox:
- Implements `setup(safe_api)`, `loop()`, `provide_telemetry()`, `on_uart_data()`, `on_event()`, and custom REST hooks (`on_http_*`).
- Local interlock logic (such as over-temperature relay cutoff) keeps executing on the node even if upstream Wi-Fi or MQTT is disconnected.
- Runtime exceptions in user code are isolated so the underlying 10BASE-T1S link and OTA recovery remain reachable.

### 3. Driver Libraries (`sensor_lib.py` & `actuator_lib.py`)
Reusable driver classes for I2C, ADC, SPI, UART/Modbus RTU, 1-Wire, GPIO, PWM, and RMT pulse outputs. Add custom drivers here and reference them by class name in `hw_config.json`.

## Core Module (25 x 18 mm)

![OpenT1S Core Module](images/opent1s_module_macro.jpeg)

- **10BASE-T1S bus routing:** Route the differential bus pair as 100 ohm (+/-10%) with <= 0.5 mm length match. Populate 100 ohm termination at the two physical ends of the trunk only and keep T-stubs under 10 cm.
- **PoDL power:** Optional 24–48V DC power over the twisted pair (5.0V / 1.0A node output) is supported via the companion OpenPoDL module.
- **Carrier integration:** Contact [xiaoqi@keetion.com](mailto:xiaoqi@keetion.com) for the full carrier pinout, footprint (KiCad / STEP), and integration package.

## Quick Start

1. Edit `hw_config.json` to match the sensors and actuators wired to your node.
2. Edit `user_ext.py` to define sampling, local alarm thresholds, or custom HTTP endpoints.
3. Upload the modified file(s) via the **Offline Studio** web console or the node OTA upload endpoint—changes take effect on the device without a full firmware reflash.

## Links

- 10BASE-T1S Field Notes: [docs/10BASE-T1S_Field_Notes.md](docs/10BASE-T1S_Field_Notes.md)
- Website & docs: [keetion.com](https://keetion.com)
- Contact: [xiaoqi@keetion.com](mailto:xiaoqi@keetion.com)

## License

The application layer, hardware manifest, and driver libraries in this repository are licensed under the **[Apache License 2.0](LICENSE)**.

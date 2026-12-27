# 10BASE-T1S Field Notes: Wiring, PLCA, and Migrating from RS-485

Practical notes from bench testing and deploying IEEE 802.3cg 10BASE-T1S multidrop buses with OpenT1S. This guide covers standard physical-layer rules and common pitfalls—useful whether you are evaluating OpenT1S or designing your own 10BASE-T1S setup.

## 1. 10BASE-T1S vs RS-485 vs Traditional Ethernet

| Property | RS-485 / Modbus RTU | 100BASE-TX Ethernet | 10BASE-T1S (IEEE 802.3cg) |
| :--- | :--- | :--- | :--- |
| Cable | 1 twisted pair (2 wires) | 4 twisted pairs (8 wires) | 1 twisted pair (2 wires) |
| Topology | Multidrop bus | Point-to-point star | Multidrop bus (standard: up to 8 nodes, 25 m) |
| Switch Required | No | Yes (1 port per node) | No |
| Nominal Bit Rate | 9.6–115.2 kbps typical | 100 Mbps | 10 Mbps (half-duplex with PLCA) |
| Media Access | Application master polling | Full-duplex switched | Hardware PLCA (collision-free transmit turns) |
| Native IP / MQTT / HTTP | No (protocol gateway needed) | Yes | Yes |
| Power on Same Wires | No | PoE (requires 4+ wires) | Optional PoDL (24–48V DC on the same 2 wires) |

When migrating from RS-485, the biggest practical gain is rarely raw megabits—it is removing custom binary framing, baud-rate mismatches, and master polling bottlenecks. Every node gets a standard IP stack, local MQTT/HTTP endpoints, and OTA updates over the same two wires.

## 2. Bus Wiring & Termination Rules

Most first-time 10BASE-T1S bring-up failures are physical-layer wiring mistakes:

- **Terminate only the two physical ends of the trunk:** Place a 100 ohm termination resistor across the twisted pair at each end of the main bus. Do **not** enable termination on intermediate drop nodes—extra parallel terminations load down the 100 ohm bus impedance and collapse signal amplitude.
- **Keep T-stubs under 10 cm:** IEEE 802.3cg specifies short drop stubs (< 10 cm) from the main trunk to each node. Long T-branches act as open-ended transmission-line stubs and cause reflections at 10BASE-T1S frequencies (DME signaling).
- **Use twisted pair, not untwisted ribbon or loose jumpers:** Standard 100 ohm unshielded twisted pair (e.g., a single pair pulled from Cat5e/Cat6 or industrial 100 ohm twisted-pair cable) works well on the bench and in cabinets. Long loose jumper wires introduce impedance discontinuities and EMI pickup.
- **Keep polarity consistent if using PoDL:** Pure AC-coupled 10BASE-T1S data tolerates pair polarity swaps on many setups, but if you inject 24–48V DC PoDL power on the bus, maintain consistent `+` / `-` wiring across all terminals.

## 3. PLCA (Physical Layer Collision Avoidance) Basics

10BASE-T1S runs half-duplex on a shared pair. Without PLCA, multiple nodes talking simultaneously fall back to CSMA/CD collisions. With PLCA enabled:

- **Exactly one Node 0 (Coordinator):** Assign PLCA Node ID `0` to one node on the bus. Node 0 periodically transmits a short beacon that starts each transmit cycle.
- **Unique Node IDs (`1..N-1`):** Every other node on the shared trunk must have a unique ID lower than the configured `node_count` (typically `8` for standard 25 m buses). Duplicate IDs cause immediate frame collisions during the same transmit opportunity (TO).
- **Keep `node_count` tight:** Setting `node_count` much larger than the actual number of nodes on your trunk adds idle slot overhead to each PLCA cycle.

## 4. Realistic Sampling Rates for Edge Sensors

Even though the 10BASE-T1S wire runs at 10 Mbps, end-to-end telemetry cadence is often bounded by the **sensor**, not the bus:

- **Fast digital / GPIO / ADC inputs:** `5–10 Hz` bus-wide sync is straightforward.
- **Slow I2C environmental sensors (SHT20, SGP41, BME680, BH1750):** Conversion times are typically 50–120 ms per read. Running the polling loop at **`1–2 Hz`** keeps I2C bus timing clean and prevents unnecessary self-heating on temperature sensors.
- **1-Wire sensors (DS18B20):** Standard 12-bit conversion takes ~750 ms; do not call blocking `convert_temp()` inside a 10 Hz loop.

## 5. Quick Bench Troubleshooting Checklist

1. **No link or intermittent drops:** Verify 100 ohm termination is present at both ends (measure ~50 ohm DC across an unpowered, AC-coupled bus only if checking passive termination resistors directly; otherwise inspect jumpers/switches on each node).
2. **Packets stall after adding a second or third node:** Check that exactly one node is configured as PLCA Node `0` and no two nodes share the same PLCA ID.
3. **High error rate on a breadboard/desk setup:** Shorten T-stubs to < 10 cm and replace loose Dupont wires with a twisted pair.
4. **Slow telemetry updates despite healthy link:** Check whether an I2C or 1-Wire sensor driver is blocking the polling loop longer than the configured loop interval.

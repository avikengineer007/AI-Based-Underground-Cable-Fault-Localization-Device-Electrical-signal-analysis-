# Wiring and Safety Guide

> [!CAUTION]
> **EXTRA-LOW-VOLTAGE BENCH MODEL ONLY (≤ 5 V DC, ≤ 100 mA)**
> This hardware is **NOT** a field instrument. Never connect it to mains power, live distribution lines, or real buried cables.

## 1. Power & Protection Wiring
1. Connect 5 V USB/bench supply $\rightarrow$ **1N5819 Schottky Diode** (anode to +5 V) $\rightarrow$ **100 mA PTC Polyfuse** $\rightarrow$ **SMBJ5.0A TVS Diode** (cathode to +5 V, anode to GND).
2. Feed the protected +5 V rail to the ESP32 `VIN`, ADS1115 `VDD`, and the Constant-Current Source.
3. Keep all grounds (`GND`) star-connected at the power entry point.

## 2. I2C & Sensor Bus (3.3 V Logic)
| Signal | ESP32 Pin | Connected To |
| :--- | :---: | :--- |
| `SDA` | GPIO 21 | ADS1115 `SDA`, SSD1306 `SDA` |
| `SCL` | GPIO 22 | ADS1115 `SCL`, SSD1306 `SCL` |
| `1-Wire` | GPIO 4 | DS18B20 `DQ` (with $4.7\text{ k}\Omega$ pull-up to 3.3 V) |
| `I_EN` | GPIO 16 | Constant-Current Source enable |
| `CAP_CHG` | GPIO 17 | Capacitance-ratio RC charge trigger |

## 3. 4-Wire Kelvin Connections to Cable Model
- **Force+ / Force-**: Carry the $10\text{ mA}$ / $50\text{ mA}$ test current into the selected conductor pair.
- **Sense+ / Sense-**: Connect directly to the cable-model test-end terminals and route to ADS1115 `AIN0` / `AIN1` (differential). Never share Force and Sense wires.

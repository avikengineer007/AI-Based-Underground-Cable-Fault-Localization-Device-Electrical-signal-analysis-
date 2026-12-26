# Bill of Materials (BOM) — Benchtop Scaled Cable Fault Locator

> **Note**: All components are rated for **extra-low-voltage (≤ 5 V DC)** benchtop operation only.

| Item | Component / Spec | Qty | Purpose | Notes |
| :--- | :--- | :---: | :--- | :--- |
| 1 | **ESP32-WROOM-32 DevKit** | 1 | Main MCU, Wi-Fi/Serial, I2C/1-Wire | 3.3 V logic |
| 2 | **ADS1115 16-bit I2C ADC Module** | 1 | High-resolution differential voltage sensing | PGA up to $\pm 0.256\text{ V}$ |
| 3 | **0.96" SSD1306 OLED (128x64, I2C)** | 1 | Local fault type & distance display | Address `0x3C` |
| 4 | **DS18B20 Temperature Sensor** | 1 | Cable-model ambient temperature | + $4.7\text{ k}\Omega$ pull-up |
| 5 | **Precision Resistors $1.00\ \Omega$, $0.1\%$, 0.25 W** | 80 | 20 segments $\times$ 4 conductors ($L_1, L_2, L_3, N$) | Metal film, $\le 50\text{ ppm}/^\circ\text{C}$ |
| 6 | **Precision Capacitors $10\text{ nF}$, $1\%$, C0G/NP0** | 60 | 20 segments $\times$ 3 phases to return | Low dielectric absorption |
| 7 | **LM334Z + 1N4148 + Precision $R_{\text{set}}$** | 1 | $10\text{ mA}$ / $50\text{ mA}$ constant-current source | Temp-compensated |
| 8 | **DIP Switches (10-pos) / Toggle Switches** | 4 | Fault injection at $100\text{ m}$ taps | L-G, L-L, Short, Open |
| 9 | **Fault Resistance Bank** ($0, 10, 100, 1\text{ k}, 10\text{ k}, 100\text{ k}\Omega$) | 1 set | Vary fault resistance $R_f$ | 1% metal film |
| 10 | **1N5819 Schottky Diode** | 1 | Reverse-polarity protection | Input rail |
| 11 | **100 mA PTC Resettable Polyfuse** | 1 | Overcurrent protection | Input rail |
| 12 | **SMBJ5.0A TVS Diode** | 1 | Overvoltage / ESD clamp | 5 V rail |
| 13 | **4-Wire Kelvin Banana / Screw Terminals** | 8 | Force+ / Force- / Sense+ / Sense- | Low contact resistance |
| 14 | **Breadboard / Perfboard + 22 AWG Hookup Wire** | 1 set | Assembly | — |

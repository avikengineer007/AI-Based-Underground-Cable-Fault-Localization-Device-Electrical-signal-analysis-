# AI-Based Underground Cable Fault Localization Device — Stage 1: Design Document

> [!CAUTION]
> **SAFETY NOTICE — BENCH MODEL ONLY (NOT A FIELD INSTRUMENT)**
> This device is strictly an **extra-low-voltage (ELV) benchtop educational and research model** operating at **≤ 5 V DC** with hardware current limiting (≤ 100 mA).
> **NEVER** connect this device, its test leads, or its cable model to mains power, live distribution lines, or real buried underground cables. Real cables carry lethal voltages, high fault energy, and induced/transient potentials that will destroy this hardware and cause severe injury or death.

---

## 1. Assumptions, Risks, and Realistic Accuracy

### 1.1 Key Engineering Assumptions
1. **Scaled Cable Model**:
   - 3 phase conductors ($L_1, L_2, L_3$) + 1 return/ground conductor ($N/G$), total length $L = 2000\text{ m}$ ($2\text{ km}$), divided into $20$ lumped segments of $\Delta l = 100\text{ m}$ each.
   - Per-100 m scaled parameters (representing a typical $11\text{ kV}$ / $240\text{ mm}^2$ XLPE copper cable scaled for 5 V bench measurement):
     - Series resistance: $R_{100} = 1.00\ \Omega \pm 0.1\%$ (0.1% metal film resistors) $\rightarrow R_{\text{total}} = 20.00\ \Omega$ per conductor.
     - Shunt capacitance (line-to-ground / line-to-return): $C_{100} = 10.0\text{ nF} \pm 1\%$ (C0G/NP0 or polypropylene film) $\rightarrow C_{\text{total}} = 200.0\text{ nF}$ per conductor.
     - *(Note: Real $240\text{ mm}^2$ Cu cable has $\sim 0.075\ \Omega/\text{km}$ and $\sim 0.25\ \mu\text{F/km}$; scaling resistance up to $10\ \Omega/\text{km}$ makes 4-wire voltage drops measurable at $10\text{–}50\text{ mA}$ within a $5\text{ V}$ budget without excessive power dissipation.)*
2. **Fault Injection**:
   - Manual DIP switches / relays at $100\text{ m}$ taps ($0, 100, 200, \dots, 2000\text{ m}$) with selectable fault resistance $R_f \in \{0\ \Omega, 10\ \Omega, 100\ \Omega, 1\text{ k}\Omega, 10\text{ k}\Omega, 100\text{ k}\Omega\}$ and an intermittent-fault toggle (e.g., microcontroller-driven reed relay or MOSFET).
3. **Measurement Hardware**:
   - **MCU**: ESP32-WROOM-32 (dual-core 240 MHz, Wi-Fi/BLE, I2C, SPI, UART).
   - **ADC**: ADS1115 (16-bit, $\pm 4.096\text{ V}$ / $\pm 2.048\text{ V}$ / $\pm 0.256\text{ V}$ PGA, up to $860\text{ SPS}$, I2C).
   - **Current Source**: Precision $10.0\text{ mA}$ / $50.0\text{ mA}$ switchable constant-current source (e.g., LM334 or op-amp + MOSFET + precision $R_{\text{sense}}$) powered from $5\text{ V}$ rail, compliance $\le 4.5\text{ V}$.
   - **Temperature Sensor**: DS18B20 or TMP117 ($\pm 0.1\ ^\circ\text{C}$ to $\pm 0.5\ ^\circ\text{C}$) mounted on the cable-model board.
   - **Display**: 0.96" SSD1306 OLED ($128 \times 64$, I2C).
4. **No Hardware TDR on ESP32**:
   - In a real cable ($v_p \approx 1.7 \times 10^8\text{ m/s}$), $100\text{ m}$ round-trip delay is $\approx 1.18\ \mu\text{s}$, and $10\text{ m}$ resolution requires $\le 118\text{ ns}$ sampling ($\ge 8.5\text{ MSPS}$). The ADS1115 ($860\text{ SPS}$) and ESP32 internal SAR ADC ($\sim 200\text{ kSPS}$ max with DMA, high noise) cannot perform hardware TDR. TDR is implemented **strictly as a separate Python simulation module**.

### 1.2 Technical Risks & Mitigations
| Risk | Impact | Mitigation |
| :--- | :--- | :--- |
| **Contact / Relay Resistance ($0.05\text{–}0.2\ \Omega$)** | Corrupts 2-wire resistance and Murray loop readings | Use **4-wire Kelvin sensing** for voltage-drop; calibrate out lead resistance in firmware. |
| **High-Resistance Faults ($R_f > 10\text{ k}\Omega$)** | Signal-to-noise ratio drops; Murray loop current becomes tiny | Use ADS1115 high-gain PGA ($\pm 0.256\text{ V}$), $N$-sample averaging with MAD outlier rejection, and ML hybrid correction. |
| **No Healthy Conductor (3-phase short / all-lines fault)** | Murray loop bridge cannot form a healthy return leg | Detect absence of healthy conductor in firmware/ML and automatically fall back to **4-wire voltage-drop** or flag **"unable to locate"** if indeterminate. |
| **Temperature Drift** | Copper/resistor TCR ($\sim 0.0039\ /^\circ\text{C}$ for Cu, $50\text{ ppm}/^\circ\text{C}$ for metal film) shifts baseline | Measure board temperature continuously and apply linear temperature compensation. |
| **Intermittent Faults** | Single-shot measurements miss transient arcs/opens | Capture burst windows ($N=32\text{–}64$ samples), extract variance/peak-to-peak/transient features, and classify as intermittent. |
| **Out-of-Range / Unseen Faults** | ML model extrapolates wildly | Enforce physics-bounds check + ML prediction uncertainty (e.g., RF tree variance / conformal interval); output `"unable to locate"` when out-of-range. |

### 1.3 Realistic Accuracy Targets (with Reasoning)
- **Fault Classification**: **95%–99% F1-score** on simulated and bench data (healthy, open, L-G, L-L, short). *Reasoning*: The electrical signatures (open = near-zero DC current + reduced capacitance; short/L-G/L-L = distinct terminal voltage ratios) are well-separated, with confusion mainly between very high-resistance L-G ($R_f \ge 50\text{ k}\Omega$) and healthy, or intermittent vs. steady.
- **Distance Estimation (Steady Low-to-Medium $R_f \le 1\text{ k}\Omega$)**: **$\pm 10\text{ m}$ to $\pm 30\text{ m}$** ($\mathbf{0.5\%\text{–}1.5\%}$ of $2000\text{ m}$). *Reasoning*: With $0.1\%$ resistors, 16-bit ADC ($7.8\ \mu\text{V}$ LSB at $\pm 0.256\text{ V}$), and 4-wire sensing, $10\text{ m}$ corresponds to $0.1\ \Omega$ ($1\text{ mV}$ at $10\text{ mA}$), well above the ADC noise floor.
- **Distance Estimation (High-Resistance $R_f = 10\text{ k}\Omega\text{–}100\text{ k}\Omega$)**: **$\pm 50\text{ m}$ to $\pm 150\text{ m}$** ($\mathbf{2.5\%\text{–}7.5\%}$ of $2000\text{ m}$), degrading to `"unable to locate"` above $\sim 100\text{ k}\Omega$ where leakage/ADC offset dominates.
- **Open-Circuit Distance (Capacitance-Ratio)**: **$\pm 20\text{ m}$ to $\pm 60\text{ m}$** ($\mathbf{1\%\text{–}3\%}$ of $2000\text{ m}$), limited by $1\%$ capacitor tolerance and stray board capacitance ($\sim 50\text{–}200\text{ pF}$).

---

## 2. System Architecture

```
+-----------------------------------------------------------------------+
|  POWER & PROTECTION (5V USB / Bench Supply)                           |
|  [5V In] -> [Schottky Reverse-Polarity] -> [100mA Polyfuse] -> [TVS]  |
+-----------------------------------------------------------------------+
                                   |
        +--------------------------+--------------------------+
        v                                                     v
+-------------------+                               +-------------------+
| Constant-Current  |                               | ESP32-WROOM-32    |
| Source (10/50 mA) |<--- GPIO Control ------------>| - I2C Master      |
+-------------------+                               | - 1-Wire (Temp)   |
        |                                           | - Wi-Fi / Serial  |
        v                                           +-------------------+
+-----------------------------------+                 ^       |       ^
| Scaled 2 km Cable Model           |                 | I2C   | I2C   | 1-Wire
| 20 x 100m segments (R=1Ω, C=10nF) |                 |       v       |
| L1, L2, L3 + Return (N/G)         |             +-------+ +-----+ +-------+
| + Fault Injection Switches/Relays |             |ADS1115| |OLED | |DS18B20|
+-----------------------------------+             |16-bit | |128x64| | Temp  |
        |                                         +-------+ +-----+ +-------+
        +--- 4-Wire Kelvin Sense Lines ----------------^
```

---

## 3. Mathematical Derivations

Let $L = 2000\text{ m}$ be the total cable length, $r$ be the resistance per unit length ($\Omega/\text{m}$), $c$ be the capacitance per unit length ($\text{F/m}$), and $x \in [0, L]$ be the fault distance from the test end.

### 3.1 Murray Loop Bridge Method (Shorts & Ground Faults)
**Condition**: Requires **at least one healthy conductor** of identical cross-section and length $L$ looped to the faulty conductor at the far end ($x = L$).

A Wheatstone bridge is formed with two known ratio arms $R_1, R_2$ at the test end, and the cable loop forming the other two arms:
- Arm 1 (healthy conductor + far-end return to fault): $R_a = r(2L - x)$
- Arm 2 (faulty conductor from test end to fault): $R_b = r x$

At bridge balance (null detector voltage $V_{\text{null}} = 0$):
$$\frac{R_1}{R_2} = \frac{R_a}{R_b} = \frac{r(2L - x)}{r x} = \frac{2L - x}{x}$$

Solving for $x$:
$$R_1 x = R_2 (2L - x) \implies x(R_1 + R_2) = 2 L R_2$$
$$\boxed{x_{\text{Murray}} = \frac{2 L R_2}{R_1 + R_2}}$$

In our digital implementation, we measure the bridge node voltages $V_1, V_2$ (or equivalently the ratio $\alpha = \frac{R_2}{R_1 + R_2}$), giving:
$$x_{\text{Murray}} = 2 L \cdot \alpha$$

**When Murray Loop is Unusable**:
1. **No healthy conductor**: e.g., 3-phase-to-ground fault or all-conductor short, where no intact return path exists.
2. **Open circuit**: infinite loop resistance ($I \approx 0$).
3. **Very high fault resistance ($R_f \gg 10\text{ k}\Omega$)**: bridge sensitivity drops below ADC noise floor.

### 3.2 Four-Wire (Kelvin) Voltage-Drop Method
A known constant current $I$ is injected into the faulty loop (e.g., $L_1$ to $N/G$ for L-G, or $L_1$ to $L_2$ for L-L). Separate high-impedance sense leads (connected to ADS1115) measure the terminal voltage $V_{\text{sense}}$ without carrying $I$, eliminating lead/contact resistance $R_{\text{lead}}$.

For a **dead short** ($R_f = 0$) on a loop of 2 conductors:
$$V_{\text{sense}} = I \cdot (2 r x) \implies \boxed{x_{\text{Vdrop}} = \frac{V_{\text{sense}}}{2 I r}}$$

When fault resistance $R_f > 0$ is present:
$$V_{\text{sense}} = I \cdot (2 r x + R_f)$$
A single-ended DC measurement cannot separate $2 r x$ from $R_f$ without an additional measurement (e.g., Murray loop or far-end open/short test). This is why **hybrid physics + ML** is valuable when $R_f$ is unknown.

### 3.3 Capacitance-Ratio Method (Open Circuits)
For an open-circuit fault at distance $x$ on conductor $L_i$, the DC resistance is $\infty$, but the shunt capacitance to return is proportional to the intact length $x$:
$$C_{\text{faulty}} = c \cdot x + C_{\text{stray}}$$
$$C_{\text{healthy}} = c \cdot L + C_{\text{stray}}$$

Using an RC charging time-constant measurement (charging through known series resistor $R_c$ from $0$ to $V_{\text{th}} = V_{cc}(1 - e^{-1}) \approx 0.632 V_{cc}$, so $\tau = R_c C$):
$$\boxed{x_{\text{cap}} = L \cdot \frac{C_{\text{faulty}} - C_{\text{stray}}}{C_{\text{healthy}} - C_{\text{stray}}} = L \cdot \frac{\tau_{\text{faulty}} - \tau_{\text{stray}}}{\tau_{\text{healthy}} - \tau_{\text{stray}}}}$$

### 3.4 Temperature Compensation, Offset Calibration & Outlier Rejection
1. **Temperature Compensation**:
   $$r(T) = r(T_0) \left[ 1 + \alpha_T (T - T_0) \right]$$
   where $T_0 = 25\ ^\circ\text{C}$ and $\alpha_T = 5 \times 10^{-5}\ /^\circ\text{C}$ for precision metal-film resistors (or $3.93 \times 10^{-3}\ /^\circ\text{C}$ for copper).
2. **Offset Calibration**:
   Before each measurement, short the ADC differential input (or measure zero-current baseline $V_{\text{offset}}$) and subtract:
   $$V_{\text{corr}} = V_{\text{raw}} - V_{\text{offset}}$$
3. **Repeated Sampling & MAD Outlier Rejection**:
   Acquire $N$ samples $\{y_1, \dots, y_N\}$ (e.g., $N = 32$). Compute median $\tilde{y}$ and Median Absolute Deviation:
   $$\text{MAD} = \text{median}(|y_i - \tilde{y}|)$$
   Reject samples where $|y_i - \tilde{y}| > 3 \cdot 1.4826 \cdot \text{MAD}$, then average the remaining inliers.

---

## 4. Error Budget (for $L = 2000\text{ m}$, $I = 10\text{ mA}$, $r = 0.01\ \Omega/\text{m}$)

| Error Source | Magnitude | Equivalent Distance Error ($\Delta x$) |
| :--- | :--- | :--- |
| **Resistor tolerance** ($0.1\%$) | $\pm 0.02\ \Omega$ over $2\text{ km}$ | $\pm 2.0\text{ m}$ |
| **Capacitor tolerance** ($1\%$) | $\pm 2\text{ nF}$ over $200\text{ nF}$ | $\pm 20.0\text{ m}$ (open-circuit only) |
| **ADS1115 offset + noise** ($\pm 0.256\text{ V}$ PGA) | $\pm 15\ \mu\text{V}$ after $N=32$ avg | $\pm 0.075\text{ m}$ |
| **Constant-current source drift** ($0.2\%$) | $\pm 20\ \mu\text{A}$ at $10\text{ mA}$ | $\pm 4.0\text{ m}$ |
| **Temperature sensor error** ($\pm 0.5\ ^\circ\text{C}$) | $\pm 0.0025\%$ (metal film) | $\pm 0.05\text{ m}$ |
| **RSS Total (4-wire / Murray, $R_f \approx 0$)** | — | **$\pm 4.5\text{ m}$ ($0.23\%$)** |
| **RSS Total (Open-circuit, Capacitance)** | — | **$\pm 20.1\text{ m}$ ($1.0\%$)** |

---

## 5. Safety Analysis
1. **Voltage Limit**: Strictly $\le 5.0\text{ V}$ DC (USB or regulated 5 V bench supply).
2. **Current Limit**:
   - Primary input protected by $100\text{ mA}$ resettable PTC polyfuse.
   - Constant-current source hardware-limited to $\le 50\text{ mA}$.
3. **Reverse-Polarity Protection**: Series Schottky diode (e.g., 1N5819) on 5 V input.
4. **Overvoltage / ESD**: 5.6 V TVS diode (e.g., SMBJ5.0A) across power rails.
5. **Labeling**: Enclosure and PCB silkscreen must clearly state: **"MAX 5V DC BENCH MODEL ONLY — DO NOT CONNECT TO MAINS OR LIVE CABLES"**.

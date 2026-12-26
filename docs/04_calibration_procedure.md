# Calibration Procedure

1. **Zero-Current Offset Calibration (`v_offset_v`)**:
   - Disable the constant-current source (`I_EN = LOW`) and short `Sense+` to `Sense-` at the test-end terminal.
   - Record 32 differential ADS1115 samples; store the median as `v_offset_v`.
2. **Constant-Current Source Verification (`i_test_a`)**:
   - Connect a calibrated $100\ \Omega$ ($0.1\%$) reference resistor across `Force+` / `Force-`.
   - Measure the 4-wire voltage $V_{\text{ref}}$ and compute $I_{\text{test}} = V_{\text{ref}} / 100.0$.
3. **Stray Capacitance Calibration (`c_stray_nf`, `c_healthy_nf`)**:
   - With all cable conductors disconnected, measure RC charging time $\tau_{\text{stray}}$ to $0.632 V_{cc}$ and record `c_stray_nf`.
   - Reconnect a known healthy 2 km conductor and record `c_healthy_nf`.
4. **Temperature Sensor Check**:
   - Verify DS18B20 reading against a reference thermometer at ambient ($\approx 25\ ^\circ\text{C}$).

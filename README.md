# AI-Based Underground Cable Fault Localization Device

> **SAFETY WARNING**: This is strictly an **extra-low-voltage (≤ 5 V DC, ≤ 100 mA) benchtop educational/research model**, **NOT** a field instrument. Never connect it to mains power, live distribution lines, or real buried cables.

## Quick Start (No Hardware Required)
```bash
# 1. Run all unit & integration tests
python -m pytest -v

# 2. Train ML models & generate comparison metrics
python -m ml.train_and_evaluate

# 3. Run simulated-rig data logger
python -m rig.data_logger --simulate-rig

# 4. Run dashboard demo
python -m dashboard.app --demo
```

## Project Structure
- `docs/`: Design document, derivations, error budget, BOM, wiring/safety guide, calibration procedure, and final report.
- `sim/`: Scaled 2 km cable simulator, physics-based estimators (Murray loop, 4-wire voltage-drop, capacitance-ratio), and optional Python TDR simulator.
- `ml/`: Dataset generator (with unseen position & resistance holdout) and Random Forest / Gradient Boosting training & evaluation pipeline.
- `firmware/`: ESP32 + ADS1115 + DS18B20 + SSD1306 OLED Arduino firmware.
- `rig/`: Serial & simulated-rig data logger.
- `dashboard/`: Python fault localization dashboard.
- `tests/`: Automated `pytest` suite.

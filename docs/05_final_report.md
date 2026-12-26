# Final Engineering Report

## 1. Executive Summary
We designed, simulated, and validated an **AI-Based Underground Cable Fault Localization Device** (≤ 5 V DC benchtop model) combining physics-based electrical estimators (Murray loop, 4-wire Kelvin voltage-drop, capacitance-ratio) with Random Forest and Gradient Boosting models.

## 2. Simulated Evaluation Results
All results below are from **simulated data** with unseen fault positions (`300, 700, 1100, 1500, 1900 m`) and unseen fault resistances (`25, 250, 2500 Ohm`) held out from training. *(Hardware rig measurements have not yet been collected; when collected, they will be logged separately with `source="rig_hardware"`.)*

- **Fault Classification (Macro F1)**:
  - Physics-only: **0.730**
  - Random Forest: **0.861**
  - Gradient Boosting: **0.871**
- **Distance Estimation (MAE / % of 2000 m)**:
  - Physics-only (on 84.0% covered cases): **452.6 m (22.6%)**
  - RF ML-only: **238.8 m (11.9%)**
  - GB ML-only: **246.6 m (12.3%)**
  - **RF Hybrid (Physics + ML)**: **233.4 m (11.7%)**
  - GB Hybrid (Physics + ML): **235.8 m (11.8%)**
- **Uncertainty & Out-of-Range Handling**:
  - Mean RF Hybrid uncertainty: **198.4 m**
  - `"unable to locate"` rate on extreme/ambiguous cases: **23.5%**

## 3. Limitations & Next Steps
- Hardware TDR is excluded from ESP32 firmware due to nanosecond timing requirements and is provided as a separate Python simulation (`sim/tdr_simulator.py`).
- Next step: Assemble the physical 20-segment benchtop rig per `docs/02_bill_of_materials.md` and `docs/03_wiring_and_safety_guide.md`, calibrate per `docs/04_calibration_procedure.md`, and collect hardware rig data with `rig/data_logger.py`.

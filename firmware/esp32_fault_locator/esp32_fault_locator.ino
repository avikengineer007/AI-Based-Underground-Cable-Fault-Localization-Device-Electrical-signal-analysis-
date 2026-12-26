/*
 * AI-Based Underground Cable Fault Localization Device — ESP32 Firmware
 * SAFETY: EXTRA-LOW-VOLTAGE BENCH MODEL ONLY (<= 5V DC, <= 100 mA).
 * NOT A FIELD INSTRUMENT. NEVER CONNECT TO MAINS OR LIVE CABLES.
 */

#include <Wire.h>
#include <Adafruit_ADS1X15.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <OneWire.h>
#include <DallasTemperature.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define ONE_WIRE_BUS 4
#define PIN_I_EN 16
#define PIN_CAP_CHG 17
#define N_BURST 32

Adafruit_ADS1115 ads;
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1);
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

// Calibration constants (updated during calibration procedure)
float v_offset_v = 0.00015f;
float i_test_a = 0.0100f;
float r_per_m_nom = 0.0100f; // 1.00 Ohm per 100m
float c_stray_nf = 0.12f;
float c_healthy_nf = 200.12f;
const float TOTAL_LENGTH_M = 2000.0f;
const float V_COMPLIANCE_V = 4.5f;

float readMedianAndMAD(float *buf, int n, float &out_std, float &out_ptp) {
  // Simple insertion sort for N=32
  for (int i = 1; i < n; i++) {
    float key = buf[i];
    int j = i - 1;
    while (j >= 0 && buf[j] > key) {
      buf[j + 1] = buf[j];
      j--;
    }
    buf[j + 1] = key;
  }
  float med = buf[n / 2];
  out_ptp = buf[n - 1] - buf[0];

  float sum = 0.0f, sum_sq = 0.0f;
  for (int i = 0; i < n; i++) {
    sum += buf[i];
  }
  float mean = sum / n;
  for (int i = 0; i < n; i++) {
    sum_sq += (buf[i] - mean) * (buf[i] - mean);
  }
  out_std = sqrt(sum_sq / n);
  return med;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_I_EN, OUTPUT);
  pinMode(PIN_CAP_CHG, OUTPUT);
  digitalWrite(PIN_I_EN, LOW);
  digitalWrite(PIN_CAP_CHG, LOW);

  Wire.begin(21, 22);
  sensors.begin();

  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("{\"error\":\"SSD1306 init failed\"}");
  } else {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 0);
    display.println("BENCH MODEL <= 5V DC");
    display.println("NOT A FIELD DEVICE");
    display.println("Initializing...");
    display.display();
    delay(1500);
  }

  if (!ads.begin()) {
    Serial.println("{\"error\":\"ADS1115 init failed\"}");
  } else {
    ads.setGain(GAIN_TWOTHIRDS); // +/- 6.144V range for 5V bench rail
    ads.setDataRate(RATE_ADS1115_860SPS);
  }
}

void loop() {
  sensors.requestTemperatures();
  float temp_c = sensors.getTempCByIndex(0);
  if (temp_c < -50.0f || temp_c > 125.0f) temp_c = 25.0f;

  digitalWrite(PIN_I_EN, HIGH);
  delay(10);

  float burst[N_BURST];
  for (int i = 0; i < N_BURST; i++) {
    int16_t raw = ads.readADC_Differential_0_1();
    burst[i] = ads.computeVolts(raw) - v_offset_v;
  }
  digitalWrite(PIN_I_EN, LOW);

  float v_std = 0.0f, v_ptp = 0.0f;
  float v_l1_n = readMedianAndMAD(burst, N_BURST, v_std, v_ptp);

  // Temperature-compensated 4-wire distance estimate
  float r_t = r_per_m_nom * (1.0f + 5e-5f * (temp_c - 25.0f));
  float dist_m = v_l1_n / (2.0f * i_test_a * r_t);
  bool unable = (v_l1_n >= V_COMPLIANCE_V * 0.98f) || (dist_m > TOTAL_LENGTH_M * 1.05f);

  // Emit JSON over Serial for Python Dashboard
  Serial.print("{\"v_l1_n\":"); Serial.print(v_l1_n, 5);
  Serial.print(",\"v_std\":"); Serial.print(v_std, 6);
  Serial.print(",\"v_ptp\":"); Serial.print(v_ptp, 5);
  Serial.print(",\"temp_c\":"); Serial.print(temp_c, 2);
  Serial.print(",\"dist_m\":"); Serial.print(unable ? -1.0f : dist_m, 1);
  Serial.println("}");

  // Update OLED
  display.clearDisplay();
  display.setCursor(0, 0);
  display.println("CABLE FAULT LOCATOR");
  display.print("V: "); display.print(v_l1_n, 3); display.println(" V");
  display.print("T: "); display.print(temp_c, 1); display.println(" C");
  if (unable) {
    display.println("Dist: UNABLE/HEALTHY");
  } else {
    display.print("Dist: "); display.print(dist_m, 1); display.println(" m");
  }
  display.display();

  delay(500);
}


/*
  Vision Tracker Gimbal — Arduino Nano firmware
  - Reads normalized target center from Serial: "TX:<x>; <y>\n"   where <x>,<y> in [0..1]
  - PI control per axis to drive two SG90 servos (pan/tilt) so that target stays near 0.5, 0.5
*/

#include <Servo.h>

// Pins
const uint8_t SERVO_PAN_PIN  = 9;   // D9
const uint8_t SERVO_TILT_PIN = 10;  // D10

// Bounds
const int SERVO_MIN = 10;   // degrees (avoid end-stops)
const int SERVO_MAX = 170;

// Setpoints (center of frame normalized)
const float SET_X = 0.5f;
const float SET_Y = 0.5f;

// PI gains (tune to your mechanics)
float Kp_x = 20.0f;
float Ki_x =  2.0f;
float Kp_y = 20.0f;
float Ki_y =  2.0f;

// Integrators
float I_x = 0.0f;
float I_y = 0.0f;

// Servo state
Servo servoPan;
Servo servoTilt;
int panDeg  = 90;
int tiltDeg = 90;

// Timing
unsigned long prevMs = 0;
const unsigned long dtMs = 20;  // 50 Hz loop

// Helpers
float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
int clampi(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }

bool parseFrame(float &x, float &y) {
  // Expect: TX:0.5000;0.5000\n
  static char buf[64];
  static uint8_t idx = 0;

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || idx >= sizeof(buf)-1) {
      buf[idx] = '\0';
      idx = 0;

      if (strncmp(buf, "TX:", 3) == 0) {
        char *semi = strchr(buf, ';');
        if (!semi) return false;
        *semi = '\0';
        x = atof(buf + 3);
        y = atof(semi + 1);
        return true;
      }
      // otherwise ignore
    } else {
      buf[idx++] = c;
    }
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  servoPan.attach(SERVO_PAN_PIN);
  servoTilt.attach(SERVO_TILT_PIN);
  servoPan.write(panDeg);
  servoTilt.write(tiltDeg);
}

void loop() {
  float x, y;
  if (parseFrame(x, y)) {
    unsigned long now = millis();
    if (now - prevMs >= dtMs) {
      float dt = (now - prevMs) / 1000.0f;
      prevMs = now;

      // Errors: positive error means target is to the LEFT/UP of center -> need to move pan left (increase) / tilt up (decrease) depending on geometry
      float ex = (SET_X - x);
      float ey = (SET_Y - y);

      // Integrators with simple anti-windup
      I_x = clampf(I_x + ex * dt, -0.5f, 0.5f);
      I_y = clampf(I_y + ey * dt, -0.5f, 0.5f);

      // Control signals
      float u_x = Kp_x * ex + Ki_x * I_x;
      float u_y = Kp_y * ey + Ki_y * I_y;

      // Map control to degrees (simple scaling)
      panDeg  = clampi(panDeg  + (int)(u_x * 10.0f), SERVO_MIN, SERVO_MAX);
      // Note: invert tilt if your mechanics require it
      tiltDeg = clampi(tiltDeg - (int)(u_y * 10.0f), SERVO_MIN, SERVO_MAX);

      servoPan.write(panDeg);
      servoTilt.write(tiltDeg);
    }
  }
}

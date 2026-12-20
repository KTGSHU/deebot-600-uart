// Deebot UART sniffer v2 - ESP32 DevKit V1 (board: "ESP32 Dev Module")
// Arduino-ESP32 core 2.x or 3.x
// Listens to both robot data lines at once and prints hex + text to the computer.
//
// Wiring:  robot black  -> ESP32 GND
//          robot yellow -> ESP32 GPIO16 (D16)   main board -> Wi-Fi module
//          robot green  -> ESP32 GPIO4  (D4)    Wi-Fi module -> main board
//          robot red    -> NOT connected
//
// Serial Monitor: 921600 baud.
//   Type n + Enter      -> try the next robot speed
//   Type anything else  -> drops a MARK line in the log (use 1, 2, 3... before each action)
//
// WARNING: the Wi-Fi module sends your Wi-Fi name and password in plain text
// on this line. Redact captures before sharing them.

const int PIN_YELLOW  = 16;
const int PIN_GREEN   = 4;
const int UNUSED_TX_Y = 17;  // leave unconnected
const int UNUSED_TX_G = 25;  // leave unconnected

const long bauds[] = {115200, 9600, 57600, 38400, 19200, 74880, 230400};
const int NUM_BAUDS = sizeof(bauds) / sizeof(bauds[0]);
int baudIndex = 0;  // starts at 115200, the robot's speed

uint8_t bufY[16], bufG[16];
int lenY = 0, lenG = 0;
unsigned long lastY = 0, lastG = 0;

void startListening() {
  long b = bauds[baudIndex];
  Serial2.end();
  Serial1.end();
  Serial2.begin(b, SERIAL_8N1, PIN_YELLOW, UNUSED_TX_Y);
  Serial1.begin(b, SERIAL_8N1, PIN_GREEN, UNUSED_TX_G);
  Serial.printf("\n=== Listening at %ld baud. n = next speed, 1/2/3... = mark ===\n", b);
}

void flushLine(const char *tag, uint8_t *buf, int &len) {
  if (len == 0) return;
  Serial.printf("%8lu %s:", millis(), tag);
  for (int i = 0; i < len; i++) Serial.printf(" %02X", buf[i]);
  for (int i = len; i < 16; i++) Serial.print("   ");  // keep text column lined up
  Serial.print("  |");
  for (int i = 0; i < len; i++) {
    Serial.print((buf[i] >= 32 && buf[i] < 127) ? (char)buf[i] : '.');
  }
  Serial.println("|");
  len = 0;
}

void readPort(HardwareSerial &port, const char *tag, uint8_t *buf,
              int &len, unsigned long &last) {
  while (port.available()) {
    buf[len++] = port.read();
    last = millis();
    if (len == 16) flushLine(tag, buf, len);
  }
  // A 20 ms pause ends a message, so each message starts on a new line
  if (len > 0 && millis() - last > 20) flushLine(tag, buf, len);
}

void handleKeyboard() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') continue;
    if (c == 'n' || c == 'N') {
      baudIndex = (baudIndex + 1) % NUM_BAUDS;
      startListening();
    } else {
      // Finish any half-printed lines so the mark lands in the right place
      flushLine("YEL", bufY, lenY);
      flushLine("GRN", bufG, lenG);
      Serial.printf("\n########## MARK %c at %lu ##########\n\n", c, millis());
    }
  }
}

void setup() {
  Serial.begin(921600);
  delay(500);
  startListening();
}

void loop() {
  handleKeyboard();
  readPort(Serial2, "YEL", bufY, lenY, lastY);
  readPort(Serial1, "GRN", bufG, lenG, lastG);
}

String inputString = "";
bool stringComplete = false;

// ===== Locker Structure =====
struct Locker {
  char id;
  int relayPin;
  bool active;
};

// ===== Define Lockers =====
Locker lockers[] = {
     { 'A', 49, false },
     { 'B', 48, false },
     { 'C', 47, false },
     { 'D', 46, false },
     { 'E', 45, false },
     { 'F', 44, false },
     { 'G', 43, false },
     { 'H', 42, false },
     { 'I', 41, false },
     { 'J', 40, false }
   };

const int NUM_LOCKERS = sizeof(lockers) / sizeof(lockers[0]);

// ===== SETUP =====
void setup() {
  Serial.begin(115200);

  for (int i = 0; i < NUM_LOCKERS; i++) {
    pinMode(lockers[i].relayPin, OUTPUT);

    // Ensure OFF at startup
    digitalWrite(lockers[i].relayPin, LOW);
  }

  Serial.println("Locker system ready");
}

// ===== LOOP =====
void loop() {
  if (stringComplete) {
    inputString.trim();  // remove \n or spaces
    Serial.print("Received: ");
    Serial.println(inputString);

    handleCommand(inputString);

    inputString = "";
    stringComplete = false;
  }
}

// ===== SERIAL EVENT =====
void serialEvent() {
  while (Serial.available()) {
    char inChar = (char)Serial.read();

    if (inChar == '\n') {
      stringComplete = true;
    } else {
      inputString += inChar;
    }
  }
}

// ===== COMMAND HANDLER =====
void handleCommand(String cmd) {

  cmd.toUpperCase();
  cmd.trim();
  cmd.replace(" ", "");

  if (cmd == "ALL0") {
    for (int i = 0; i < NUM_LOCKERS; i++) {
      setLocker(lockers[i], false);
    }
    return;
  } else if (cmd == "ALL1") {
    for (int i = 0; i < NUM_LOCKERS; i++) {
      setLocker(lockers[i], true);
    }
    return;
  }

  int start = 0;

  while (start < cmd.length()) {
    int commaIndex = cmd.indexOf(',', start);
    if (commaIndex == -1) commaIndex = cmd.length();

    String pair = cmd.substring(start, commaIndex);
    pair.trim();

    // ===== FORMAT: A1 =====
    if (pair.length() >= 2) {
      char lockerId = pair.charAt(0);
      char action = pair.charAt(1);

      if (action == '1') {
        controlLocker(lockerId, true);
      } else if (action == '0') {
        controlLocker(lockerId, false);
      } else {
        Serial.println("Invalid action");
      }
    } else {
      Serial.println("Invalid format");
    }

    start = commaIndex + 1;
  }
}


// ===== CONTROL LOCKER =====
void controlLocker(char id, bool state) {
  for (int i = 0; i < NUM_LOCKERS; i++) {
    if (lockers[i].id == id) {
      setLocker(lockers[i], state);
      return;
    }
  }

  Serial.println("Locker not found");
}

// ===== SET LOCKER STATE =====
void setLocker(Locker &locker, bool state) {
  locker.active = state;
  digitalWrite(locker.relayPin, state ? HIGH : LOW);
  Serial.print("Locker ");
  Serial.print(locker.id);
  Serial.print(" -> ");
  Serial.println(state ? "ON" : "OFF");
}
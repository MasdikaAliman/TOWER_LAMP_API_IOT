
#include <WiFi.h>
#include <PubSubClient.h>

#define ssid "Masdika"
#define pass "12345678"

// #define ssid "test"
// #define pass "erilsanjaya"

#define USE_WIFI
// #define USE_ETHERNET

#include <PubSubClient.h>

struct Locker {
  char id;
  int relayPin;
  bool active;
};



#ifdef USE_WIFI
#include <WiFi.h>
WiFiClient netClient;
const char* server = "broker.emqx.io";
#define GREEN_LED 10
#define RED_LED 12


// ===== Define Lockers =====
Locker lockers[] = {
  { 'A', PA27, false },
  { 'B', PA15, false }
};

const int NUM_LOCKERS = sizeof(lockers) / sizeof(lockers[0]);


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
void setLocker(Locker& locker, bool state) {
  locker.active = state;
  digitalWrite(locker.relayPin, state ? HIGH : LOW);
  Serial.print("Locker ");
  Serial.print(locker.id);
  Serial.print(" -> ");
  Serial.println(state ? "ON" : "OFF");
}

#endif

#ifdef USE_ETHERNET
#include <SPI.h>
#include <Ethernet.h>
EthernetClient netClient;

byte mac[] = { 0xDE, 0xED, 0xBA, 0xFE, 0xFE, 0xED };
IPAddress server(172, 16, 0, 2);
#endif

// ===== MQTT =====

String mqtt_topic = "LockerRoom/control";
String mqtt_status_topic = "LockerRoom/status";

PubSubClient client(netClient);
void handleMessage(String message) {
  message.toUpperCase();
  message.trim();
  message.replace(" ", "");
  String statusMsg = "";

  // ===== HANDLE ALL COMMAND =====
  if (message == "ALL0" || message == "ALL1") {
    bool state = (message == "ALL1");

    for (int i = 0; i < NUM_LOCKERS; i++) {
      char locker = lockers[i].id;

      controlLocker(locker, state);

      statusMsg += locker;
      statusMsg += ":";
      statusMsg += (state ? "1" : "0");
      statusMsg += ",";
    }
  }

  else {
    int start = 0;

    while (start < message.length()) {
      int commaIndex = message.indexOf(',', start);
      if (commaIndex == -1) commaIndex = message.length();

      String pair = message.substring(start, commaIndex);
      pair.trim();

      // ===== FORMAT: A1 =====
      if (pair.length() >= 2) {
        char locker = pair.charAt(0);
        char action = pair.charAt(1);

        if (locker >= 'A' && locker <= 'P' && (action == '0' || action == '1')) {

          if (action == '1') {
            Serial.print("OPEN ");
            controlLocker(locker, true);
            Serial.println(locker);
            // Serial2.print("OPEN:");
            // Serial2.println(locker);
          } else {
            Serial.print("CLOSE ");
            controlLocker(locker, false);
            Serial.println(locker);
            // Serial2.print("CLOSE:");
            // Serial2.println(locker);
          }

          statusMsg += locker;
          statusMsg += ":";
          statusMsg += (action == '1' ? "1" : "0");
          statusMsg += ",";
        }
      }

      start = commaIndex + 1;
    }
  }

  // ===== REMOVE LAST COMMA =====
  if (statusMsg.length() > 0) {
    statusMsg.remove(statusMsg.length() - 1);
  }

  // ===== PUBLISH STATUS =====
  if (client.connected()) {
    client.publish(mqtt_status_topic.c_str(), statusMsg.c_str());
    Serial.print("Published: ");
    Serial.println(statusMsg);
  }
}


void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";

  for (int i = 0; i < length; i++) {
    message += (char)payload[i];
  }

  message.trim();

  Serial.print("Message arrived [");
  Serial.print(topic);
  Serial.print("] ");
  Serial.print(mqtt_topic.c_str());
  Serial.print(" ");
  Serial.println(message);
  if (strcmp(topic, mqtt_topic.c_str()) == 0) {
    handleMessage(message);
  }
}

void network_setup() {

#ifdef USE_WIFI
  Serial.println("Connecting WiFi...");
  WiFi.begin(ssid, pass);

  for (int i = 0; i < NUM_LOCKERS; i++) {
    pinMode(lockers[i].relayPin, OUTPUT);

    // Ensure OFF at startup
    digitalWrite(lockers[i].relayPin, LOW);
  }


  // WiFi.mode(WIFI_STA);
  pinMode(RED_LED, OUTPUT);
  pinMode(GREEN_LED, OUTPUT);

  while (WiFi.status() != WL_CONNECTED) {
    delay(1000);
    Serial.print(".");
    digitalWrite(GREEN_LED, LOW);
    digitalWrite(RED_LED, HIGH);
  }

  digitalWrite(GREEN_LED, HIGH);
  digitalWrite(RED_LED, LOW);

  Serial.println("\nWiFi connected");
  Serial.println(WiFi.localIP());
#endif

#ifdef USE_ETHERNET
  Serial.println("Starting Ethernet...");
  Ethernet.begin(mac, ip);
  delay(1500);

  Serial.print("Ethernet IP: ");
  Serial.println(Ethernet.localIP());
#endif
}

void reconnect() {
  // Loop until we're reconnected
  String clientId = "clientId";  // ClientID
  clientId += String(random(0xffffff), HEX);
  while (!client.connected()) {
    Serial.print("Attempting MQTT connection...");
    // Attempt to connect
    if (client.connect(clientId.c_str())) {
      Serial.println("connected");
      client.subscribe(mqtt_topic.c_str());
    } else {
      Serial.print("failed, rc=");
      Serial.print(client.state());
      Serial.println(" try again in 5 seconds");
      // Wait 5 seconds before retrying
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);

  network_setup();
  client.setServer(server, 1883);
  client.setCallback(callback);

  delay(1500);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();
  // put your main code here, to run repeatedly:
}

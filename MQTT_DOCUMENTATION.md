# Smart Locker MQTT Technical Documentation

MQTT-based control system for managing smart locker relays over WiFi or Ethernet Module.

---

## Broker & Connection

| Property      | Value |
|---------------|------|
| Broker Server | `192.168.88.62` |
| Port          | `1883` |
| Protocol      | MQTT |
| Auth          | None |


---

## Topics

| Topic | Direction | Description                                                       |
|-------|-----------|-------------------------------------------------------------------|
| `LockerRoom/control` | **Subscribe** (inbound) | Send commands to control lockers                                  |
| `LockerRoom/status` | **Publish** (outbound) | Device publishes locker states after every command<br/> for debug |

---

## Control Topic — `LockerRoom/control`

Publish messages to this topic to control the lockers.

### Command Format

#### Individual Locker Control

Control one or more lockers in a single message using comma-separated pairs:

```
{LOCKER_ID}{ACTION}
```

| Part | Values | Description |
|------|--------|-------------|
| `LOCKER_ID` | `A` – `P` | Locker identifier |
| `ACTION` | `1` | Turn ON (open) |
| `ACTION` | `0` | Turn OFF (close) |

Multiple lockers are separated by commas, spaces are ignored, and input is **case-insensitive**.

**Examples:**

| Message | Effect |
|---------|--------|
| `A1` | Turn ON locker A |
| `B0` | Turn OFF locker B |
| `A1,B1` | Turn ON locker A and B |
| `A0,B1,C0` | Turn OFF A, ON B, turn OFF C |
| `a1,b0` | Same as `A1,B0` (case-insensitive) |

---

#### Bulk Commands

| Message | Effect |
|---------|--------|
| `ALL1` | Turn **ON** all lockers |
| `ALL0` | Turn **OFF** all lockers |

---

## Status Topic — `LockerRoom/status`

After every command is processed, the device publishes a status message to `LockerRoom/status` confirming the new state of each affected locker.

### Status Format

```
{LOCKER_ID}:{STATE},{LOCKER_ID}:{STATE},...
```

| Part | Values | Description |
|------|--------|-------------|
| `LOCKER_ID` | `A` – `P` | Locker identifier |
| `STATE` | `1` | Locker is ON |
| `STATE` | `0` | Locker is OFF |

**Examples:**

| Command Sent | Status Published |
|---|---|
| `A1` | `A:1` |
| `B0` | `B:0` |
| `A1,B0` | `A:1,B:0` |
| `ALL1` (2 lockers) | `A:1,B:1` |
| `ALL0` (2 lockers) | `A:0,B:0` |

---

## Quick Examples

### Using MQTTX / MQTT Explorer (GUI)

1. Connect to `192.168.88.62` on port `1883` must in one networks
2. Subscribe to `LockerRoom/status` to monitor responses
3. Publish to `LockerRoom/control` with your command

---

### Using `mosquitto_pub` (CLI)

```bash
# Turn ON locker A
mosquitto_pub -h 192.168.88.62 -t "LockerRoom/control" -m "A1"

# Turn OFF locker B
mosquitto_pub -h 192.168.88.62 -t "LockerRoom/control" -m "B0"

# Turn ON both locker A and B
mosquitto_pub -h 192.168.88.62 -t "LockerRoom/control" -m "A1,B1"

# Turn OFF all lockers
mosquitto_pub -h 192.168.88.62 -t "LockerRoom/control" -m "ALL0"

# Turn ON all lockers
mosquitto_pub -h 192.168.88.62 -t "LockerRoom/control" -m "ALL1"

# Subscribe and listen to status
mosquitto_sub -h 192.168.88.62 -t "LockerRoom/status"
```

---

### Using Python (`paho-mqtt`)

```python
import paho.mqtt.client as mqtt

BROKER = "192.168.88.62"
PORT = 1883
CONTROL_TOPIC = "LockerRoom/control"
STATUS_TOPIC = "LockerRoom/status"

def on_connect(client, userdata, flags, rc):
    print("Connected with result code:", rc)
    client.subscribe(STATUS_TOPIC)

def on_message(client, userdata, msg):
    print(f"[STATUS] {msg.payload.decode()}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, PORT)
client.loop_start()

# Turn ON locker A
client.publish(CONTROL_TOPIC, "A1")

# Turn OFF locker B
client.publish(CONTROL_TOPIC, "B0")

# Control multiple lockers at once
client.publish(CONTROL_TOPIC, "A1,B0")

# Turn off all
client.publish(CONTROL_TOPIC, "ALL0")
```

---

### Using Node.js (`mqtt`)

```javascript
const mqtt = require("mqtt");

const client = mqtt.connect("mqtt://192.168.88.62:1883");

client.on("connect", () => {
  console.log("Connected");

  // Subscribe to status topic
  client.subscribe("LockerRoom/status");

  // Turn ON locker A
  client.publish("LockerRoom/control", "A1");

  // Turn OFF all
  client.publish("LockerRoom/control", "ALL0");
});

client.on("message", (topic, message) => {
  console.log(`[${topic}] ${message.toString()}`);
});
```

---


## Startup Behavior

- All locker relays are set to **OFF** on boot
- The device connects to WiFi, then connects to the MQTT broker
- Once connected, it subscribes to `LockerRoom/control` and is ready to receive commands
---

*MQTT Broker: 192.168.88.62 (private) · Protocol: MQTT  · Port: 1883*

import time
import paho.mqtt.client as mqtt
import serial
import serial.tools.list_ports
from serial_com import SerialCom


def find_by_vid_pid(vid=None, pid=None):
    ports = serial.tools.list_ports.comports()

    for port in ports:
        if vid and pid:
            if port.vid == vid and port.pid == pid:
                return port.device

        # fallback: description match
        if "Arduino" in port.description or "CH340" in port.description:
            return port.device

    return None


port = find_by_vid_pid(vid=0x1A86, pid=0x7523)  # CH340 example

serial_com = SerialCom(
    baud_rate=115200,
    com_port=port
)

MQTT_BROKER = "broker.emqx.io"
MQTT_CONTROL_TOPIC = "LockerRoom/control"
MQTT_STATUS_TOPIC = "LockerRoom/status"

serial_com.open()


def handle_message(message: str):
    message = message.strip()
    status_list = []

    if message in ["ALL0", "ALL1"]:
        state = (message == "ALL1")

        for locker in range(ord('A'), ord('P') + 1):
            l = chr(locker)

            cmd = f"{l}{1 if state else 0}\n"
            serial_com.write_data(cmd)

            print(f"{'OPEN' if state else 'CLOSE'} {l}")
            status_list.append(f"{l}:{int(state)}")

    else:
        pairs = message.split(",")

        for pair in pairs:
            pair = pair.strip()

            if len(pair) == 2:
                locker = pair[0]
                action = pair[1]

                if 'A' <= locker <= 'P' and action in ['0', '1']:
                    cmd = f"{locker}{action}\n"
                    serial_com.write_data(cmd)

                    print(f"{'OPEN' if action=='1' else 'CLOSE'} {locker}")
                    status_list.append(f"{locker}:{action}")

    status_msg = ",".join(status_list)
    client.publish(MQTT_STATUS_TOPIC, status_msg)
    print("Published:", status_msg)


def on_message(client, userdata, msg):
    payload = msg.payload.decode()
    print(f"Message [{msg.topic}] {payload}")

    if msg.topic == MQTT_CONTROL_TOPIC:
        handle_message(payload)


client = mqtt.Client()
client.on_message = on_message

client.connect(MQTT_BROKER, 1883)
client.subscribe(MQTT_CONTROL_TOPIC)

client.loop_start()   # ✅ NON-BLOCKING

print("Running... Press Ctrl+C to exit")

try:
    while True:
        time.sleep(1)

except KeyboardInterrupt:
    print("\nShutting down...")

    client.loop_stop()
    client.disconnect()
    serial_com.close()
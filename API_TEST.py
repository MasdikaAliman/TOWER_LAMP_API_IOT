from fastapi import FastAPI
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

app = FastAPI()


@app.on_event("startup")
def startup_event():
    serial_com.open()

@app.on_event("shutdown")
def shutdown_event():
    serial_com.close()



def send_serial(cmd: str):
    try:
        # if serial not available → reconnect
        if serial_com.serial_obj is None or not serial_com.serial_obj.is_open:
            print("Serial not connected, attempting reconnect...")
            serial_com.attempt_reconnect()

        serial_com.write_data(cmd)
        print(f"Sent: {cmd.strip()}")

    except Exception as e:
        print(f"Write failed: {e}")
        print("Trying reconnect again...")
        serial_com.attempt_reconnect()


@app.get("/open")
# http://127.0.0.1:8000/open?lockers=A,B,C
def open_locker(lockers: str):
    # lockers = "A,B,C"
    cmd = ""

    for l in lockers.split(","):
        cmd += f"{l.strip()}1,"

    cmd = cmd.rstrip(",") + "\n"

    send_serial(cmd)

    return {"status": "opened", "lockers": lockers}

@app.get("/close")
# http://127.0.0.1:8000/close?lockers=A,B,C
def close_locker(lockers: str):
    cmd = ""

    for l in lockers.split(","):
        cmd += f"{l.strip()}0,"

    cmd = cmd.rstrip(",") + "\n"

    send_serial(cmd)

    return {"status": "closed", "lockers": lockers}


@app.get("/close_all")
# http://127.0.0.1:8000/close_all
def close_all():
    send_serial("ALL0\n")
    return {"status": "all closed"}

@app.get("/open_all")
# http://127.0.0.1:8000/open_all
def close_all():
    send_serial("ALL1\n")
    return {"status": "all open"}

#uvicorn main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


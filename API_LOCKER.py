from datetime import datetime
from typing import Dict, List, Literal, Optional
from fastapi import FastAPI, HTTPException, Path
import serial
import serial.tools.list_ports
from serial_com import SerialCom
from pydantic import BaseModel, Field, field_validator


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

lamp_state: Dict[str, int] = {}


app = FastAPI()

class LockerCommand(BaseModel):
    lockerRoom: List[str]
    status: int  # 1 = ON, 0 = OFF

class TowerLightRequest(BaseModel):
    set: List[LockerCommand]

class ProcessedItem(BaseModel):
    """One successfully parsed locker entry."""
    input:  str                  = Field(..., description="Original input string")
    mapped: str                  = Field(..., description="Resolved single-letter key")
    state:  Literal["ON", "OFF"] = Field(..., description="Resulting lamp state")


class InvalidItem(BaseModel):
    """One rejected locker entry with reason."""
    input:  str = Field(..., description="Original input string")
    reason: str = Field(..., description="Why this entry was rejected")


class ConflictItem(BaseModel):
    """Two commands that disagree on the same lamp key."""
    locker: str       = Field(..., description="The conflicting lamp key")
    states: List[int] = Field(..., min_length=2, max_length=2,
                               description="The two conflicting status values")


class TowerLightResponse(BaseModel):
    """Response for POST /towerlight."""
    status:      Literal["success", "failed"]
    message:     Optional[str]       = Field(None, description="Error message if failed")
    processed:   List[ProcessedItem] = Field(default=[], description="Successfully parsed entries")
    invalid:     List[InvalidItem]   = Field(default=[], description="Rejected entries")
    # conflicts:   List[ConflictItem]  = Field(default=[], description="Conflicting commands")
    raw_command: Optional[str]       = Field(default=None, description="Serial command string sent")
    timestamp:   datetime

class LampStatus(BaseModel):
    """Status of a single lamp key inside the all-lamps map."""
    state: Literal["ON", "OFF"] = Field(..., description="Human-readable state")
    value: Literal[0, 1]        = Field(..., description="Raw integer value")


class AllLampsResponse(BaseModel):
    """Response for GET /towerlight."""
    status:    Literal["ok"]
    message:   Optional[str]           = Field(None, description="Informational message")
    total:     int                     = Field(0,  description="Total lamps tracked")
    on_count:  int                     = Field(0,  description="Number of lamps ON")
    off_count: int                     = Field(0,  description="Number of lamps OFF")
    lamps:     Dict[str, LampStatus]   = Field(default={}, description="Per-key lamp status")
    timestamp: datetime




@app.on_event("startup")
def startup_event():
    serial_com.open()

@app.on_event("shutdown")
def shutdown_event():
    serial_com.close()


def send_serial(cmd: str):
    try:

        serial_com.write_data(cmd)
        print(f"Sent: {cmd.strip()}")

    except Exception as e:
        print(f"Write failed: {e}")
        print("Trying reconnect again...")
        serial_com.attempt_reconnect()


@app.post("/towerlight", response_model=TowerLightResponse)
def locker_mapping(payload: TowerLightRequest) -> TowerLightResponse:

    locker_state_map: Dict[str, int] = {}
    processed: List[ProcessedItem]   = []
    invalid:   List[InvalidItem]     = []
    conflicts: List[ConflictItem]    = []

    if serial_com.is_connected():
        print("Serial not connected, attempting reconnect...")
        serial_com.attempt_reconnect()
        if serial_com.is_connected():
            return TowerLightResponse(
                status="failed",
                message="Serial Not Connect",
                # conflicts=conflicts,
                timestamp=datetime.utcnow(),
            )

    for item in payload.set:
        status = item.status

        for locker in item.lockerRoom:
            original = locker
            locker = locker.strip().upper()

            # INVALID: tidak ada huruf depan
            if len(locker) < 1 or not ('A' <= locker[0] <= 'Z'):
                invalid.append(InvalidItem(
                    input=original,
                    reason="Invalid format (must start with A-Z)"
                ))
                continue

            key = locker[0]

            # CONFLICT DETECTION
            if key in locker_state_map:
                if locker_state_map[key] != status:
                    conflicts.append(ConflictItem(
                        locker=key,
                        states=[locker_state_map[key], status]
                    ))
            else:
                locker_state_map[key] = status

            processed.append(ProcessedItem(
                input=original,
                mapped=key,
                state="ON" if status == 1 else "OFF"
            ))

    #  PRIORITAS: conflict → gagal
    if conflicts:
        return TowerLightResponse(
            status="failed",
            message="Conflict detected",
            # conflicts=conflicts,
            invalid=invalid,
            processed=processed,
            timestamp=datetime.utcnow(),
        )


    #  kalau semua invalid
    if not locker_state_map:
        return TowerLightResponse(
            status="failed",
            message="No valid command",
            invalid=invalid,
            timestamp=datetime.utcnow(),
        )

    # generate command
    valid_cmd = [f"{k}{v}" for k, v in locker_state_map.items()]
    final_cmd = ",".join(valid_cmd) + "\n"

    send_serial(final_cmd)

    lamp_state.update(locker_state_map)

    return TowerLightResponse(
        status="success",
        message="Success Send",
        processed=processed,
        invalid=invalid,
        raw_command=final_cmd.strip(),
        timestamp=datetime.utcnow(),
    )



@app.post("/towerlamp/on")
def turn_on_all():
    cmd = "ALL1"

    if serial_com.is_connected():
        print("Serial not connected, attempting reconnect...")
        serial_com.attempt_reconnect()
        if serial_com.is_connected():
            return TowerLightResponse(
                status="failed",
                message="Serial Not Connect",
                # conflicts=conflicts,
                timestamp=datetime.utcnow(),
            )

    send_serial(cmd + "\n")
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        lamp_state[ch] = 1
    return {
        "status": "success",
        "action": "ON_ALL",
        "processed": [
            {"range": "A-Z", "state": "ON"}
        ],
        "raw_command": cmd,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/towerlamp/off")
def turn_off_all():
    cmd = "ALL0"

    if serial_com.is_connected():
        print("Serial not connected, attempting reconnect...")
        serial_com.attempt_reconnect()
        if serial_com.is_connected():
            return TowerLightResponse(
                status="failed",
                message="Serial Not Connect",
                # conflicts=conflicts,
                timestamp=datetime.utcnow(),
            )

    send_serial(cmd + "\n")
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        lamp_state[ch] = 0
    return {
        "status": "success",
        "action": "OFF_ALL",
        "processed": [
            {"range": "A-Z", "state": "OFF"}
        ],
        "raw_command": cmd,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/all_lamp_status", response_model=AllLampsResponse)
def get_all_lamps()->AllLampsResponse:
    if not lamp_state:
        return AllLampsResponse(
            status="ok",
            message="No Lamp State has been set",
            timestamp=datetime.utcnow(),
            total = 0,
            on_count=0,
            off_count=0
        )
    lamps = {
        key: LampStatus(
            state="ON" if val == 1 else "OFF",
            value=val,  # type: ignore[arg-type]
        )
        for key, val in sorted(lamp_state.items())
    }

    return AllLampsResponse(
        status="ok",
        total=len(lamps),
        on_count=sum(1 for v in lamp_state.values() if v == 1),
        off_count=sum(1 for v in lamp_state.values() if v == 0),
        lamps= lamps,
        timestamp=datetime.utcnow(),
        message=""
    )

@app.get("/towerlamp_status/{key}")
def get_lamp_by_key(
        key: str = Path(..., min_length=1, max_length=1, description="Lamp letter A-Z")
):
    key = key.strip().upper()

    if not ('A' <= key <= 'Z'):
        raise HTTPException(
            status_code=422,
            detail=f"Invalid key '{key}'. Must be a single letter A-Z.",
        )

    if key not in lamp_state:
        raise HTTPException(
            status_code=404,
            detail=f"Lamp '{key}' has no recorded state yet. Send a POST command first.",
        )

    val = lamp_state[key]

    return {
        "status": "ok",
        "key": key,
        "state": "ON" if val == 1 else "OFF",
        "value": val,
        "timestamp": datetime.utcnow()
    }


@app.get("/")
async def root():
    return {
        "name": "Document OCR API",
        "version": "2.0.0",
        "endpoints": {"POST all tower lamp off": "/towerlamp/off",
                      "POST all tower lamp on": "/towerlamp/on",
                      "POST On or Off on specific lockerRoom Lamp" : "/towerlight",
                      "GET all lamp states": "/all_lamp_status",
                      "GET tower lamp status": "/towerlamp_status/{key} e.g /towerlamp_status/A"},
        "docs": "/docs"
    }

#uvicorn main:app --reload
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


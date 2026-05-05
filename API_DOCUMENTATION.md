# Locker Room API Technical Documentation (Latest)

A REST API built with **FastAPI** to control locker lamps/relays via serial communication (CH340/Arduino via USB serial at 115200 baud).

---

## Base URL

```
http://localhost:8000
```

---

## Endpoints

---

## 1. `POST /towerlight`

Advanced control using JSON body with **group mapping + conflict detection**.

### Request Body

```json
{
  "set": [
    {
      "lockerRoom": ["A001", "A999"],
      "status": 1
    },
    {
      "lockerRoom": ["B123"],
      "status": 0
    }
  ]
}
```

### Fields

| Field      | Type             | Required | Description                           |
| ---------- | ---------------- | -------- | ------------------------------------- |
| set        | array            | Yes      | List of locker command blocks (min 1) |
| lockerRoom | array of string  | Yes      | Locker room IDs (min 1 item)          |
| status     | integer (0 or 1) | Yes      | 1 = ON, 0 = OFF                       |

### Behavior

* Only the **first letter** of each locker ID is used as the lamp key:
  * `A001`, `A999` → key `A`
* Numbers and trailing characters are ignored
* Multiple IDs mapping to the same letter → **one lamp channel**

### Rules

| Case                          | Behavior                        |
| ----------------------------- | ------------------------------- |
| Valid input (e.g. `A001`)     | Converted to key A, sent serial |
| Invalid input (e.g. `001`)    | Added to `invalid` list         |
| Conflict (`A ON` + `A OFF`)   | Request fails, returns `failed` |
| All inputs invalid            | Returns `failed / No valid command` |

### Success Response

```json
{
  "status": "success",
  "message": "Success Send",
  "processed": [
    {"input": "A001", "mapped": "A", "state": "ON"},
    {"input": "B123", "mapped": "B", "state": "OFF"}
  ],
  "invalid": [],
  "raw_command": "A1,B0",
  "timestamp": "2026-04-24T08:32:00"
}
```

### Invalid Input Response

```json
{
  "status": "failed",
  "message": "No valid command",
  "processed": [],
  "invalid": [
    {"input": "001", "reason": "Invalid format (must start with A-Z)"}
  ],
  "raw_command": null,
  "timestamp": "2026-04-24T08:32:00"
}
```

---

## 2. `POST /towerlamp/on`

Turn **ON all lamps** (keys A–Z).

### Request

* Method: `POST`
* Body: `None`

### Example

```bash
curl -X POST http://localhost:8000/towerlamp/on
```

### Response

```json
{
  "status": "success",
  "action": "ON_ALL",
  "processed": [
    {"range": "A-Z", "state": "ON"}
  ],
  "raw_command": "ALL1",
  "timestamp": "2026-04-24T08:31:00"
}
```

> Also updates the internal `lamp_state` for all A–Z keys so `GET /all_lamp_status` reflects the change immediately.

---

## 3. `POST /towerlamp/off`

Turn **OFF all lamps** (keys A–Z).

### Request

* Method: `POST`
* Body: `None`

### Example

```bash
curl -X POST http://localhost:8000/towerlamp/off
```

### Response

```json
{
  "status": "success",
  "action": "OFF_ALL",
  "processed": [
    {"range": "A-Z", "state": "OFF"}
  ],
  "raw_command": "ALL0",
  "timestamp": "2026-04-24T08:31:00"
}
```

---

## 4. `GET /all_lamp_status`

Return the current ON/OFF state of **every lamp** tracked since the server started.

### Request

* Method: `GET`
* Body: `None`

### Example

```bash
curl http://localhost:8000/all_lamp_status
```

### Response (lamps have been set)

```json
{
  "status": "ok",
  "message": "",
  "total": 2,
  "on_count": 1,
  "off_count": 1,
  "lamps": {
    "A": {"state": "ON",  "value": 1},
    "B": {"state": "OFF", "value": 0}
  },
  "timestamp": "2026-04-24T08:35:00"
}
```

### Response (no lamps set yet)

```json
{
  "status": "ok",
  "message": "No Lamp State has been set",
  "total": 0,
  "on_count": 0,
  "off_count": 0,
  "lamps": {},
  "timestamp": "2026-04-24T08:35:00"
}
```

---

## 5. `GET /towerlamp_status/{key}`

Return the ON/OFF state of **one specific lamp** by its letter key.

### Request

* Method: `GET`
* Path parameter: `key` — single letter A–Z (case-insensitive)

### Example

```bash
curl http://localhost:8000/towerlamp_status/A
```

### Success Response

```json
{
  "status": "ok",
  "key": "A",
  "state": "ON",
  "value": 1,
  "timestamp": "2026-04-24T08:36:00"
}
```

### Error Responses

| HTTP Code | Reason                                                  |
| --------- | ------------------------------------------------------- |
| 422       | Key is not a valid A–Z letter                           |
| 404       | Lamp has no recorded state yet — send a POST first      |

---

## Serial Command Reference

| API Endpoint          | Serial Command | Scope              |
| --------------------- | -------------- | ------------------ |
| `POST /towerlight`    | `A1,B0,...`    | Per key (comma-separated) |
| `POST /towerlamp/on`  | `ALL1`         | All keys A–Z       |
| `POST /towerlamp/off` | `ALL0`         | All keys A–Z       |

---

## Response Fields

| Field       | Type    | Endpoints             | Description                                  |
| ----------- | ------- | --------------------- | -------------------------------------------- |
| status      | string  | All                   | `success` / `failed` / `ok`                 |
| message     | string  | All                   | Status detail or error info                  |
| processed   | array   | `/towerlight`         | Valid entries with mapped key and state      |
| invalid     | array   | `/towerlight`         | Rejected entries with reasons                |
| raw_command | string  | `/towerlight`, bulk   | Exact serial command string sent             |
| timestamp   | string  | All                   | ISO 8601 UTC datetime                        |
| action      | string  | Bulk on/off           | `ON_ALL` or `OFF_ALL`                        |
| lamps       | object  | `/all_lamp_status`    | Map of key → `{state, value}`               |
| total       | integer | `/all_lamp_status`    | Total number of tracked lamps                |
| on_count    | integer | `/all_lamp_status`    | Number of lamps currently ON                 |
| off_count   | integer | `/all_lamp_status`    | Number of lamps currently OFF               |
| key         | string  | `/towerlamp_status`   | Single lamp letter (A–Z)                    |
| state       | string  | `/towerlamp_status`   | `ON` or `OFF`                               |
| value       | integer | `/towerlamp_status`   | Raw value: `1` = ON, `0` = OFF              |

> **Note:** The `conflicts` field has been removed from all responses. Conflict is detected internally — when a conflict occurs the request returns `status: failed` and `message: "Conflict detected"` with no conflict detail in the body.

---

## Quick Test

### Curl

```bash
# Set lamp A ON and lamp B OFF
curl -X POST http://localhost:8000/towerlight \
  -H "Content-Type: application/json" \
  -d '{"set":[{"lockerRoom":["A001"],"status":1},{"lockerRoom":["B001"],"status":0}]}'

# Turn ON all lamps
curl -X POST http://localhost:8000/towerlamp/on

# Turn OFF all lamps
curl -X POST http://localhost:8000/towerlamp/off

# Get all lamp states
curl http://localhost:8000/all_lamp_status

# Get state of lamp A only
curl http://localhost:8000/towerlamp_status/A
```

---

## Interactive Docs

| UI      | URL                         |
| ------- | --------------------------- |
| Swagger | http://localhost:8000/docs  |
| ReDoc   | http://localhost:8000/redoc |

---

## Endpoint Summary

| Method | Endpoint                  | Description                             |
| ------ | ------------------------- | --------------------------------------- |
| POST   | `/towerlight`             | Set specific lamps ON/OFF via JSON      |
| POST   | `/towerlamp/on`           | Turn ON all lamps (A–Z)                |
| POST   | `/towerlamp/off`          | Turn OFF all lamps (A–Z)               |
| GET    | `/all_lamp_status`        | Get current state of all tracked lamps  |
| GET    | `/towerlamp_status/{key}` | Get state of one specific lamp          |
| GET    | `/`                       | API info and endpoint listing           |
| GET    | `/docs`                   | Swagger interactive documentation       |
| GET    | `/redoc`                  | ReDoc documentation                     |

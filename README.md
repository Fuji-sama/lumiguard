<div align="center">

# LumiGuard

**See, feel, and understand what you can't hear.**  
A smart home and assistive system designed for deaf and hard-of-hearing people.

![ESP32](https://img.shields.io/badge/Hardware-ESP32%20DevKit%20V1-E7352C?style=flat-square&logo=espressif&logoColor=white)
![Wokwi](https://img.shields.io/badge/Simulation-Wokwi-2B7FFF?style=flat-square)
![MQTT](https://img.shields.io/badge/Protocol-MQTT%20%2F%20Mosquitto-660066?style=flat-square&logo=eclipsemosquitto&logoColor=white)
![Docker](https://img.shields.io/badge/Deploy-Docker%20Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![AI](https://img.shields.io/badge/Edge%20AI-Random%20Forest%20(11.6%20KB)-6F42C1?style=flat-square)

</div>

---

## About the Project

**LumiGuard** is a smart home and assistive system built for deaf and hard-of-hearing users. It continuously monitors home sensors (gas, temperature, motion, sound, and vibrations) and turns critical events into clear visual and tactile signals.

It combines **two AI systems**:
- **Embedded Edge AI (`model_rf.h`)** — a lightweight Random Forest model (8 trees, 6 features, 3 classes: `normal`, `frappe`, `effraction`, F1 `0.9981`) running directly on the **ESP32** at 100 Hz to detect knocks and break-ins.
- **Assistant AI (`ZINA IA`)** — an LLM-connected assistant in the dashboard that answers questions about the home and helps manage daily tasks.

From the dashboard, users can monitor live alerts and remotely control the **door lock**, **window**, **faucet**, and **each room lamp individually**.

---

## Architecture

```mermaid
flowchart LR
    subgraph EDGE["Edge (ESP32 / Wokwi)"]
        S["Sensors (MPU6050 x2, DHT22, PIR, Gas, Sound)"]
        RF["Embedded AI (model_rf.h)"]
        A["Actuators (3 Servos, Fan LED, Water LED, 5 Lamps)"]
        S --> RF --> A
    end

    subgraph FOG["Fog (Docker)"]
        MQ["Mosquitto MQTT Broker + EMQX Bridge"]
        NR["Node-RED"]
        SQ["SQLite Buffer & Sync"]
        DB["Streamlit Dashboard & ZINA IA"]
        MQ --> NR
        MQ --> SQ
        MQ <--> DB
    end

    subgraph CLOUD["Cloud (Docker)"]
        API["FastAPI REST API"]
        CDB["SQLite Database & Model Registry"]
        API --> CDB
    end

    EDGE <-->|"MQTT (broker.emqx.io)"| MQ
    SQ -->|"HTTP / JSON"| API
    DB <-->|"HTTP / JSON"| API
```

---

## Hardware & Simulated Components (Edge)

Simulated in **Wokwi** (`03_Simulation/edge/`):

| Component | Qty | Role | Pin(s) |
| --- | :---: | --- | --- |
| **ESP32 DevKit V1** | 1 | Main microcontroller running FreeRTOS (4 tasks) & embedded AI | — |
| **MPU6050** | 2 | Vibration & shock sensors (window `0x68`, faucet `0x69`) | `D21` (SDA), `D22` (SCL) |
| **DHT22** | 1 | Temperature sensor (fire detection `≥ 50 °C`) | `D15` |
| **PIR Motion Sensor** | 1 | Presence / movement detection | `D13` |
| **Gas Sensor (MQ-2, simulated)** | 1 | Gas leak detection (`> 2500` alert) | `D35` |
| **Sound Sensor (simulated)** | 1 | Acoustic level input for the Edge AI | `D34` |
| **Push Button** | 1 | Doorbell (interrupt-driven) | `D14` |
| **Servo Motors** | 3 | Door lock, Window, Faucet (`0°` closed / `90°` open) | `D32`, `D16` (RX2), `D17` (TX2) |
| **Alert & Status LEDs** | 5 | Red alert, Green status, Vibration, Blue fan, Cyan water | `D27`, `D26`, `D25`, `D33`, `D2` |
| **Room Lamp LEDs** | 5 | Cuisine, Salle de bain, Chambre 1, Chambre 2, Hall | `D4`, `D5`, `D18`, `D19`, `D23` |

---

## Tools & Technologies

| Layer | Tools & Libraries |
| --- | --- |
| **Edge (ESP32)** | C++ / Arduino, FreeRTOS, Wokwi, `PubSubClient`, `ArduinoJson`, `Adafruit MPU6050`, `DHT sensor library`, `ESP32Servo` |
| **Fog (Local Stack)** | Docker & Docker Compose, Eclipse Mosquitto 2 (with EMQX bridge), Node-RED, SQLite, Streamlit, `paho-mqtt` |
| **Cloud (Backend)** | FastAPI, SQLite, Python, REST API with token auth |
| **AI & Data** | Python, NumPy, Pandas, custom Random Forest exported to C header (`model_rf.h`), LLM integration for ZINA IA |
| **Collaboration** | Git & GitHub |

---

## Project Structure

```text
lumiguard/
├── 01_Documents/       # Milestones, Gantt, reports, state of the art
├── 02_Architecture/    # MQTT topics, REST API specs, diagrams
├── 03_Simulation/
│   ├── edge/           # ESP32 firmware (sketch.cpp, model_rf.h, diagram.json)
│   ├── fog/            # Mosquitto, Node-RED, SQLite sync, Streamlit dashboard
│   └── cloud/          # FastAPI backend & model registry
├── 04_Donnees/         # Synthetic dataset generation & processed CSV
├── 05_IA/              # Training script, C header export & test vectors
├── 06_Mesures/         # Benchmarks & metrics (metrics_wp6.json)
└── docker-compose.yml  # Full Fog + Cloud stack
```

---

> **Note:** LumiGuard is an educational prototype and simulation. It is not intended to replace certified gas/smoke detectors or commercial security locks.

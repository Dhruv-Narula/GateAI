# 🚗 GateAI

GateAI is a self-hosted smart gate access control system built on a Raspberry Pi. It combines computer vision, license plate recognition, and a modern web dashboard to automatically identify vehicles, verify authorization, log detections, and control gate access.

The project is designed to be modular, allowing new cameras, detection engines, and hardware to be added without major changes to the rest of the system.

---

## Features

### Dashboard
- Live camera feed
- Real-time system status
- CPU, memory, storage, and temperature monitoring
- Gate status monitoring
- Recent activity feed
- Remote access through Tailscale

### Vehicle Management
- Add and remove authorized vehicles
- Persistent vehicle database
- Vehicle ownership information
- Detection simulator for testing without a camera

### Detection History
- SQLite database
- Permanent detection logging
- Search by license plate
- Filter authorized and unauthorized detections
- Confidence score tracking

---

## Current Progress

### Completed

- Multi-page web dashboard
- Live MJPEG camera streaming
- Modular Flask backend
- Vehicle database
- Detection simulator
- SQLite detection history
- Live Socket.IO updates
- Remote access using Tailscale

### In Progress

- FastALPR integration
- Gate relay controller
- Camera management
- Settings page

### Planned

- Automatic gate opening
- Multiple camera support
- Snapshot gallery
- Detection analytics
- Mobile-friendly interface
- User authentication
- Notifications
- Gate scheduling

---

## Architecture

```text
                Camera
                   │
                   ▼
          Camera Manager
                   │
                   ▼
     License Plate Recognition
                   │
                   ▼
          Vehicle Database
                   │
        ┌──────────┴──────────┐
        ▼                     ▼
 Authorization           Detection History
        │                     │
        └──────────┬──────────┘
                   ▼
            Dashboard Server
                   │
            Socket.IO Updates
                   │
                   ▼
              Web Dashboard
                   │
                   ▼
             Relay Controller
```

---

## Project Structure

```text
GateAI
│
├── app.py
├── camera/
├── dashboard/
│   ├── api/
│   ├── models/
│   ├── routes/
│   ├── static/
│   ├── templates/
│   └── utils/
│
├── services/
├── gate/
├── relay/
├── lpr/
├── data/
├── logs/
├── snapshots/
└── archive/
```

---

## Technologies

- Python
- Flask
- Flask-SocketIO
- OpenCV
- SQLite
- HTML
- CSS
- JavaScript
- Tailscale

---

## Hardware

### Development Hardware

- Raspberry Pi 3B
- USB Webcam
- Raspberry Pi OS

### Planned Hardware

- Outdoor IP Camera
- Gate Relay
- Weatherproof Enclosure

---

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/GateAI.git
cd GateAI
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows:

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python app.py
```

---

## Roadmap

- [x] Live Dashboard
- [x] Live Camera Stream
- [x] Vehicle Database
- [x] Vehicle Simulator
- [x] Detection History
- [ ] FastALPR Integration
- [ ] Relay Controller
- [ ] Automatic Gate Opening
- [ ] Multiple Cameras
- [ ] Mobile Application

---

## Screenshots

Screenshots will be added as the dashboard and remaining pages are completed.

---

## License

This project is licensed under the MIT License.

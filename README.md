# 🚗 GateAI

GateAI is a self-hosted smart gate access control system built on a Raspberry Pi. It combines computer vision, license plate recognition, and a modern web dashboard to automatically identify vehicles, verify authorization, log detections, record events, and control gate access.

The project is designed to be modular, allowing new cameras, detection engines, and hardware to be added without major changes to the rest of the system.

---

## Features

### Dashboard
- Live camera feed
- Automatic camera reconnection
- Live camera audio
- Push-to-talk through the camera speaker
- Real-time system status
- CPU, memory, storage, and temperature monitoring
- Gate status monitoring
- Recent activity feed
- Home, Away, and Night security modes
- Remote access through Tailscale
- Responsive desktop and mobile interface

### Vehicle Management
- Add and remove authorized vehicles
- Persistent vehicle database
- Vehicle ownership information
- Authorized and unauthorized vehicle classification
- Detection simulator for testing

### Detection History
- SQLite database
- Permanent detection logging
- Search by license plate
- Filter authorized and unauthorized detections
- Confidence score tracking
- Individual and bulk deletion

### Recordings
- Automatic recording when vehicles are detected
- H.264 video recording
- Audio included in saved recordings
- Recordings organized by date
- Plate and authorization information added to filenames
- Browser playback
- Individual and bulk recording deletion
- Automatic storage retention
- Configurable maximum recording storage

### Security and Accounts
- User authentication
- Owner, admin, and user roles
- Family-based access
- Family invitations
- Password reset
- Login rate limiting
- CSRF protection
- Authenticated WebRTC access

### Camera Integration
- Reolink IP camera support
- Reolink vehicle detection events
- Automatic ALPR triggering
- Automatic recording triggering
- Live RTSP video
- Low-latency WebRTC audio
- Push-to-talk
- Automatic camera feed reconnection

### Gate Scheduling
- Automatic gate schedules
- Configurable open and close actions
- Persistent schedule storage
- Background schedule worker

---

## Current Progress

### Completed

- Multi-page web dashboard
- Responsive mobile interface
- Live MJPEG camera streaming
- Automatic camera reconnection
- Modular Flask backend
- Vehicle database
- Detection simulator
- SQLite detection history
- Live Socket.IO updates
- FastPlateOCR integration
- YOLO license plate detection
- Reolink vehicle detection integration
- Automatic vehicle recordings
- Audio in saved recordings
- Recording browser and playback
- Bulk recording deletion
- Automatic recording storage retention
- Live camera audio
- Push-to-talk
- Home, Away, and Night security modes
- User authentication
- Family accounts and roles
- Family invitations
- Password reset
- Gate scheduling
- Gate controller abstraction
- GPIO relay support
- USB HID relay support
- Physical USB relay control tested successfully
- Authenticated WebRTC signaling
- Remote access using Tailscale
- Automated local backups

### In Progress

- Physical gate relay installation
- Real vehicle ALPR testing
- Final camera positioning and tuning
- Gate position sensing
- Reolink siren controls

### Planned

- Automatic physical gate opening
- Multiple camera support
- Detection analytics
- Notifications
- Off-device backups
- Easier installation and deployment

---

## Architecture

```text
                Reolink Camera
                     │
          ┌──────────┼──────────┐
          │          │          │
          ▼          ▼          ▼
   Vehicle Events   Video     Audio
          │          │          │
          ▼          │          ▼
  Detection Worker   │       go2rtc
          │          │          │
          ▼          │          ▼
 License Plate       │       WebRTC
 Recognition         │          │
          │          │          ▼
          ▼          │        nginx
   Vehicle Database  │          │
          │          │          ▼
   ┌──────┴──────┐   │   GateAI Authentication
   ▼             ▼   │          │
Authorized   Unauthorized       ▼
   │             │        Web Dashboard
   └──────┬──────┘
          ▼
 Detection History
          │
          ├──────────────► Recording Manager
          │
          ▼
   Dashboard Server
          │
     Socket.IO Updates
          │
          ▼
     Web Dashboard
          │
          ▼
    Gate Controller
          │
        ┌──────┼──────┐
        ▼      ▼      ▼
 Simulation  GPIO  USB HID
                      │
                      ▼
                 Gate Relay
```

---

## Project Structure

```text
GateAI
│
├── app.py
├── requirements.txt
│
├── auth/
├── camera/
├── dashboard/
│   ├── api/
│   ├── models/
│   ├── routes/
│   ├── static/
│   ├── templates/
│   └── utils/
│
├── detection/
├── gate/
├── recording/
├── reolink/
├── relay/
├── settings/
├── services/
├── data/
├── recordings/
├── images/
├── logs/
├── runtime/
└── archive/
```

---

## Technologies

- Python
- Flask
- Flask-Login
- Flask-SocketIO
- OpenCV
- YOLO
- FastPlateOCR
- SQLite
- FFmpeg
- FFprobe
- go2rtc
- WebRTC
- nginx
- HTML
- CSS
- JavaScript
- Tailscale
- Tailscale Funnel
- hidapi
- systemd

---

## Hardware

### Current Hardware

- Raspberry Pi 3B
- Reolink RLC-811WA IP camera
- USB HID relay module
- Raspberry Pi OS
- LiftMaster LA400 gate system

### Planned Hardware

- Gate-side dry-contact relay wiring
- Gate position sensor
- Final outdoor installation hardware

---

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/GateAI.git
cd GateAI
```

Create a virtual environment:

```bash
python3 -m venv .venv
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

Configure the required environment variables in `.env`.

Run the application:

```bash
python app.py
```

GateAI can also be configured as a systemd service so it starts automatically when the Raspberry Pi boots.

---

## Roadmap

- [x] Live Dashboard
- [x] Live Camera Stream
- [x] Automatic Camera Reconnection
- [x] Vehicle Database
- [x] Vehicle Simulator
- [x] Detection History
- [x] FastPlateOCR Integration
- [x] YOLO Plate Detection
- [x] Automatic Recordings
- [x] Recording Audio
- [x] Recording Management
- [x] Reolink Vehicle Detection
- [x] Live Camera Audio
- [x] Push-to-Talk
- [x] Home / Away / Night Modes
- [x] User Authentication
- [x] Family Accounts and Roles
- [x] Password Reset
- [x] Gate Scheduling
- [x] Relay Controller Software
- [x] GPIO Relay Support
- [x] USB HID Relay Support
- [x] GateAI-to-USB-Relay Control Testing
- [x] Authenticated WebRTC Signaling
- [x] Authenticated Remote Access
- [x] Automated Local Backups
- [ ] Physical Gate Relay Installation
- [ ] Real Vehicle ALPR Testing
- [ ] Final Camera Positioning
- [ ] Gate Position Sensor
- [ ] Automatic Physical Gate Opening
- [ ] Reolink Siren Controls
- [ ] Wi-Fi Recovery Testing
- [ ] Day and Night Recognition Testing
- [ ] Moving and Angled Plate Testing
- [ ] Off-Device Backups
- [ ] Final Reliability Testing

---

## Screenshots

Screenshots will be added as the dashboard and remaining pages are completed.

---

## License

This project is licensed under the MIT License.

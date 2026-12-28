# GateAI

### AI-Powered Driveway Access Control and Home Security

**Designed and developed by Dhruv Narula**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-C51A4A?style=flat-square&logo=raspberrypi&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![Status](https://img.shields.io/badge/Status-Completed-success?style=flat-square)

---

## Project Overview

GateAI is an independently developed intelligent driveway access control and home security system that combines artificial intelligence, computer vision, embedded systems, wireless communication, and full-stack software development.

The system automatically recognizes approaching vehicles, identifies their license plates, verifies authorization, and opens the gate for authorized vehicles without requiring traditional remote controls.

What began as a personal project to automate my family's driveway gate evolved into a comprehensive security and access management platform running on a Raspberry Pi.

**Project Timeline:** July–December 2026

**Development:** Independent engineering project

**Project Status:** Completed and connected to the physical gate

---

## Key Features

### Artificial Intelligence and Computer Vision

- Automatic License Plate Recognition (ALPR)
- YOLO-based license plate detection
- FastPlateOCR character recognition
- OpenCV image preprocessing and enhancement
- License plate localization and cropping
- Recognition confidence scoring
- Automated vehicle authorization
- Configurable recognition attempts
- Local AI processing without cloud-based recognition

### Intelligent Gate Automation

- Authorized vehicle-based gate opening logic
- Manual gate control
- USB HID relay integration
- Long-range LoRa communication architecture
- Scheduled automation
- Configurable relay activation
- Simulation and hardware testing modes
- Adjustable automatic closing controls

    K --> L[Gate Operator]
    B --> M[Video Recording]
    B --> N[Flask Backend]
    N --> O[Web Dashboard]
    M --> O
    I --> O
    O --> P[Remote Access]
```

The system separates computer vision, hardware control, recording, authentication, and dashboard functionality into independent modules to improve maintainability and scalability.

---

## How It Works

1. The security camera detects an approaching vehicle.
2. GateAI receives the vehicle detection event.
3. The system captures and processes camera images.
4. YOLO identifies the license plate region.
5. OpenCV crops and enhances the license plate image.
6. FastPlateOCR recognizes the plate characters.
7. GateAI compares the recognized plate against its authorized vehicle database.
8. Authorized vehicles generate a gate-opening request, and the gate opens.
9. Vehicle activity is recorded in the system history.
10. The web dashboard updates in real time.

All license plate recognition is performed locally on the Raspberry Pi.

---

## Engineering Challenges and Solutions

### 1. License Plate Recognition Accuracy

**Challenge**

License plates were difficult to recognize consistently because of camera angles, lighting conditions, image quality, and background interference.

**Solution**

I developed a multi-stage recognition pipeline combining YOLO, OpenCV, and FastPlateOCR. Rather than processing the entire camera image, the system identifies the license plate region, crops it, and enhances the image before character recognition.

This approach improved recognition performance during saved-image testing.

### 2. Long-Range Wireless Communication

**Challenge**

The driveway gate is approximately 100–150 feet from the main processing system. Relying exclusively on Wi-Fi for hardware control introduced connectivity and reliability challenges.

**Solution**

I developed a LoRa-based communication architecture using Ebyte wireless transceivers.

This separates low-bandwidth gate control signals from the higher-bandwidth camera video stream and provides an alternative communication method for the physical gate interface.

USB relay activation and local LoRa input triggering were successfully tested, and the system now operates the physical gate.
| LiftMaster Gate Operator | Physical gate operation |
| SECO-LARM Magnetic Contact Sensor | Gate position sensing |
- Controlled a physical USB relay through the web dashboard.
- Tested LoRa input triggering for wireless hardware communication.
- Integrated the system with the physical gate so authorized vehicles open it automatically.
git clone https://github.com/Dhruv-Narula/GateAI.git
cd GateAI

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

The application requires additional configuration for camera credentials, recognition models, authentication, networking, and hardware interfaces.

```bash
python app.py
```

Physical hardware should only be connected after compatibility and safety validation.

---

## Privacy and Safety

GateAI performs license plate recognition locally rather than sending vehicle images to an external recognition service.

Private credentials, account information, vehicle records, and surveillance recordings are excluded from the public source distribution.

GateAI is an engineering project designed to supplement existing gate access and safety systems. Physical gate integration must preserve manufacturer-provided safety mechanisms.

---

## Conclusion

GateAI represents the integration of artificial intelligence, computer engineering, software development, cybersecurity, and wireless communication into a working real-world engineering project.

Throughout development, I encountered challenges involving recognition accuracy, wireless connectivity, hardware compatibility, computational limitations, and application security.

Solving these challenges required experimentation, research, debugging, and continuous refinement across both hardware and software.

The completed project demonstrates how affordable embedded computing hardware can be used to develop an intelligent, locally processed access control and home security platform that operates a real gate.

Future refinements focus on long-term reliability and additional features.

---

## Author

**Dhruv Narula**

Independent Developer and Project Creator

July–December 2026

---

**GateAI — Intelligent Access. Local Processing. Connected Security.**

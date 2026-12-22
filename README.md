# Kutsuriya — Smart Pill Dispenser & Intake Verification

**University team project (4 members · Hardware & Design Lead) · ESP32, EasyEDA PCB, SketchUp 3D Print, IR Sensor, ESP32-CAM, MediaPipe**

Kutsuriya is an automatic pill dispenser designed to reduce missed doses and confirm that medication is actually dispensed and taken.

## My Role & What I Built Hands-On

- **Hardware, PCB & Mechanical Enclosure (built hands-on):** Led the system concept and hardware implementation—designed the schematic and single-layer **PCB in EasyEDA**, modeled and **3D-printed the enclosure (SketchUp / STL / G-code)**, and **soldered and assembled the working prototype** that reliably dispenses pills.
- **Firmware & Vision Integration (AI-assisted coding + real-hardware debugging):** Defined feature specifications, wrote targeted bug-fix requirements (button debounce, DFPlayer audio cutoff timing, Blynk AM/PM Time Input conversion), and tested the ESP32 controller, `ESP32-CAM` + MediaPipe intake verification script (`vision/cam_verify.py`), and web interface on the physical machine.

## Key Engineering Features

- **Hardware Peripherals:** ESP32 controlling `DS3231 RTC`, `ILI9341 TFT` display, `28BYJ-48` stepper motor, infrared (IR) pill-drop sensor, `DFPlayer Mini` voice module, push buttons, and `ESP32-CAM`.
- **Dispense Verification & Fault Recovery:** Because a stepper motor can rotate even when a pill jams, an IR sensor verifies every dispense. If no pill is detected, the system retries automatically (up to **16 attempts**) and logs an error without double-counting the dose.
- **Design for Testability (Blynk Test Mode):** Added a test mode that compresses the **30-minute post-meal wait into 10 seconds** without altering live RTC clock time.
- **Camera Intake Verification:** `ESP32-CAM` streams frames to a Python OpenCV + MediaPipe Hand/Face Landmarker script to verify pill-taking gestures and send LINE notifications (credentials removed in `vision/cam_verify.py`).

## Hardware PCB & System Flowchart

| Custom EasyEDA PCB Artwork | System Control Flowchart |
| :---: | :---: |
| ![Kutsuriya EasyEDA PCB](assets/PCBKutsuriya.png) | ![Kutsuriya System Flowchart](assets/kutsuriya_flowchart.png) |

[← Back to Profile](https://github.com/Supharek)

# Kutsuriya — Smart Pill Dispenser with Custom LiFePO₄ Power System

**University team project (4 members · Hardware & Design Lead) · ESP32, EasyEDA PCB, SketchUp 3D Print, LiFePO₄ 32140 (3.2V 15Ah) + BMS, USB Type-C, IR Sensor, ESP32-CAM, Blynk IoT**

Kutsuriya is a portable automatic pill dispenser designed to help users take medication on time and confirm pill intake.

## My Role & What I Built Hands-On

- **Hardware, PCB, Mechanical Enclosure & Power System (built hands-on):** Led the concept and hardware implementation—designed the schematic and single-layer **PCB in EasyEDA**, modeled and **3D-printed the enclosure (SketchUp / STL / G-code)**, and **soldered and assembled the working prototype** that dispenses pills reliably.
- **Custom Portable Power Supply:** Built the standalone battery power pack using a **32140 LiFePO₄ cell (3.2V 15Ah)** with a **BMS protection board**, **USB Type-C charging module**, and main **power switch** so the unit can operate reliably for extended periods without staying plugged into wall power.
- **ESP32 Control, Blynk IoT & Vision Integration:** Integrated the ESP32 controller with peripherals (`DS3231 RTC`, `ILI9341 TFT`, `28BYJ-48` stepper motor, `IR` sensor, `DFPlayer Mini`), tested live device operation through **Blynk IoT**, and integrated `ESP32-CAM` + Python MediaPipe Hand/Face Landmarker (`vision/cam_verify.py`) to verify pill-taking gestures and send LINE notifications (credentials removed).

## Hardware PCB & System Flowchart

| Custom EasyEDA PCB Artwork | System Control Flowchart |
| :---: | :---: |
| ![Kutsuriya EasyEDA PCB](assets/PCBKutsuriya.png) | ![Kutsuriya System Flowchart](assets/kutsuriya_flowchart.png) |

[← Back to Profile](https://github.com/Supharek)

# Kutsuriya

**Automatic pill dispenser prototype · ESP32, C++, DS3231, stepper motor, infrared sensor**

The motor can turn even when a pill gets stuck. I used an infrared sensor to check whether a pill actually passed through the dispenser.

## Tracking a dispense

I wrote a non-blocking state machine using `millis()`. It manages reminders, button confirmation and the post-meal delay while keeping the display and controls responsive.

| Event | Firmware response |
| --- | --- |
| The scheduled time arrives | Play the reminder and wait for confirmation. |
| The dispense cycle starts | Drive the stepper and check the infrared sensor. |
| The sensor detects no pill | Retry the motor movement up to 16 times. |
| The retry limit is reached | Log the error without counting a successful dispense. |

## Testing a long wait

Waiting 30 minutes for each post-meal test made iteration slow. I added a Blynk test mode that shortened this interval to 10 seconds. The DS3231 clock kept real time, so I could repeat the sequence without resetting the clock.

[← All projects](https://github.com/Supharek#selected-projects)

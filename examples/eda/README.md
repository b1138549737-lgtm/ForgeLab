# ForgeLab F02 signal-path sample

The original native drafts (native/ForgeLab-A and native/ForgeLab-B) are one-page, reduced-symbol schematics. U1 represents only the three relevant ESP32-S3-WROOM-1 signal pads, not all module pins, power rails, a production PCB or a verified complete device. J1 is **our own** 4-pin, 3.3 V I²C display connector contract: 1 GND, 2 3V3, 3 SDA, 4 SCL. It is not the pinout of every SSD1306 OLED. Verify the actual display's datasheet before using any physical device. No hardware action is part of this demo.

Native file source: make_demo.py; the sheet `Display/Bus` routes only the two bus signals. A joins J1.3 to U1.12; B joins J1.3 to U1.18; both join J1.4 to U1.17. These are authored connections, not CLI export results. Project GUIDs and saved metadata differ by revision. Simulated/*.net files are handwritten parser tests, NOT exports of those native files.

Provenance: original symbols, line geometry, fixture texts and generator for ForgeLab. No Espressif CAD library, vendor drawing, vendor software or third-party assets are embedded. You may use, copy, modify and redistribute these original sample drawings and fixtures, including for competition reproduction; they are provided without warranty. Linked vendor documents/software are not redistributed or relicensed.

Sources: [EasyEDA Pro folder format](https://github.com/easyeda/easyeda-eprj3-format), [first-party format implementation](https://github.com/easyeda/easyeda-eprj3-skill), [module pin table](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf#page=11). See ../../docs/eda-integration.md for status and commands.

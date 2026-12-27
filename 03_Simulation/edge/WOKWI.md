# Wokwi project (Edge, ESP32)

Link (first version by Djamel): https://wokwi.com/projects/482489883631912961

Files
- src/sketch.cpp     : firmware (4 FreeRTOS tasks, MQTT, sensors, LEDs, servo, room lamps, embedded RF AI)
- include/model_rf.h : Random Forest model exported from 05_IA/models/model_rf.h (8 trees, 6 features, 3 classes)
- diagram.json       : parts and wires
- libraries.txt      : Arduino libraries

## Changes made to the first version
- ts is now the real time in ms (NTP), so the Cloud database and the latency tests are correct
  (falls back to millis() until the time is received)
- 5 room lamps added (cuisine, salle_de_bain, chambre1, chambre2, hall) on GPIO 4, 5, 18, 19, 23;
  their state is sent in the sensor message, field "lampes"
- lamps can be changed from the Serial Monitor (`lampe chambre1 on`) or by MQTT on
  m2i2a/equipe04/fog/commande/lampes with {"chambre1": 1, "hall": 0}
- event ids are unique after a reboot (ev-<boot id>-<number>)
- messages are built with snprintf (64-bit ts, lampes object), buffers enlarged
- the Edge reads the model message on edge/commande/modele and prints the version (simulated update)
- embedded ML model integrated: include/model_rf.h is included by src/sketch.cpp; tacheAcquisition
  now samples at 100 Hz (10 ms) into a 1-second circular buffer (100 samples), extracts the 6 features
  (vib_rms, vib_peak, crest_factor, n_impulses, sound_energy, dur_above_thresh), and runs rf_predict_raw()
  every 250 ms to trigger frappe / effraction alerts (gas, fire, and doorbell still use their dedicated logic)
- diagram.json: LED ids matched to their real function (led_rouge = GPIO27, led_verte = GPIO26,
  led_vibreur = GPIO25), missing GND wire added on the MPU6050

## How to test in Wokwi
Note: in the Wokwi web editor, add `model_rf.h` as a file in the project next to `sketch.cpp`.
Serial Monitor should show: [IA] Modele Random Forest charge..., [NTP], [MQTT] Connecte, then
[TELEMETRIE] {"ts":17...,"ia_classe":"normal","lampes":{...}}.
Type `lampe chambre1 on` in the Serial Monitor: the lamp lights and the next message shows "chambre1":1.

## Still to do
- sends to the public broker broker.emqx.io (a bridge to the local Mosquitto is needed)
- PubSubClient publishes at QoS 0 only (the report asks QoS 1 for events)
- not compiled on a real ESP32 toolchain here: if Wokwi shows a compile error, send it

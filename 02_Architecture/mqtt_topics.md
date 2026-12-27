# Topics MQTT

Prefix: `m2i2a/equipe04/`

| Topic | Direction | QoS | Content |
|---|---|---|---|
| edge/capteurs | Edge -> Fog | 0 | Preprocessed telemetry, every second |
| edge/evenements | Edge -> Fog | 0 (PubSubClient limit) | Decided events: knock, doorbell, gas, fire, break-in |
| fog/resultats | Fog -> dashboard | 1 | Intrusion, prowler, face recognised |
| fog/notifications | Fog -> phone | 1 | Messages and permission requests |
| fog/commande/serrure | Fog -> Edge | 1 | Open / close (Fog only, via ACL) |
| edge/commande/modele | Fog -> Edge | 1, retained | New model parameters |

## Payload (telemetry)
```json
{ "ts": 1731657600123, "vib_rms": 0.12, "son": 310, "pir": 0,
  "gaz": 180, "temp": 24.5, "mode": "maison", "capteur_ok": true }
```

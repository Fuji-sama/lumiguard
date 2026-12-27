#include <WiFi.h>
#include <time.h>
#include <sys/time.h>
#include <esp_system.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>
#include <DHT.h>
#include <ESP32Servo.h>
#include "model_rf.h"

const char* WIFI_SSID   = "Wokwi-GUEST";
const char* WIFI_PASS   = "";
const char* MQTT_BROKER = "broker.emqx.io";
constexpr int MQTT_PORT = 1883;

const char* TOPIC_TELEMETRIE = "m2i2a/equipe04/edge/capteurs";
const char* TOPIC_EVENEMENTS = "m2i2a/equipe04/edge/evenements";
const char* TOPIC_STATUT     = "m2i2a/equipe04/edge/statut";
const char* TOPIC_SERRURE     = "m2i2a/equipe04/fog/commande/serrure";
const char* TOPIC_FENETRE_CMD = "m2i2a/equipe04/fog/commande/fenetre";
const char* TOPIC_ROBINET_CMD = "m2i2a/equipe04/fog/commande/robinet";
const char* TOPIC_LAMPES_CMD  = "m2i2a/equipe04/fog/commande/lampes";
const char* TOPIC_MODELE      = "m2i2a/equipe04/edge/commande/modele";

constexpr uint8_t ADDR_MPU_FENETRE = 0x68;
constexpr uint8_t ADDR_MPU_ROBINET = 0x69;

constexpr int PIN_CAPTEUR_SON   = 34;
constexpr int PIN_CAPTEUR_GAZ   = 35;
constexpr int PIN_CAPTEUR_PIR   = 13;
constexpr int PIN_CAPTEUR_DHT   = 15;
constexpr int PIN_BOUTON_PORTE  = 14;
constexpr int PIN_LED_VERT      = 26;
constexpr int PIN_LED_ROUGE     = 27;
constexpr int PIN_VIBREUR       = 25;
constexpr int PIN_VENTILATEUR   = 33;
constexpr int PIN_SERVO_SERRURE = 32;
constexpr int PIN_SERVO_FENETRE = 16;
constexpr int PIN_SERVO_ROBINET = 17;
constexpr int PIN_LED_EAU       = 2;

constexpr int NB_LAMPES = 5;
const char* NOMS_LAMPES[NB_LAMPES] = {"cuisine", "salle_de_bain", "chambre1", "chambre2", "hall"};
const int   PINS_LAMPES[NB_LAMPES] = {4, 5, 18, 19, 23};

constexpr int   SEUIL_GAZ_ALERTE       = 2500;
constexpr int   SEUIL_GAZ_REPOS        = 1800;
constexpr float SEUIL_FEU_TEMP         = 50.0f;
constexpr float IA_SEUIL_IMPULSION     = 1.2f;
constexpr int   IA_TAILLE_FENETRE      = 100;
constexpr unsigned long PERIODE_ACQ_MS = 10UL;
constexpr unsigned long PERIODE_IA_MS  = 250UL;
constexpr unsigned long DUREE_HYSTERESIS_MS = 60000UL;
constexpr unsigned long PERIODE_DHT_MS      = 2000UL;
constexpr unsigned long ANTI_REBOND_CHOC_MS = 1500UL;
constexpr unsigned long ANTI_REBOND_FEU_MS  = 5000UL;

struct MesuresCapteurs {
  float vibration_rms;
  float vibration_robinet;
  int   niveau_son;
  int   mouvement_pir;
  int   niveau_gaz;
  float temperature_c;
  bool  donnees_valides;
  int   classe_ia;
};

enum TypeAlerte {
  ALERTE_FRAPPE = 1,
  ALERTE_SONNETTE = 2,
  ALERTE_GAZ = 3,
  ALERTE_INCENDIE = 4,
  ALERTE_EFFRACTION = 5
};

struct EvenementMqtt {
  TypeAlerte    type;
  uint64_t      ts_ms;
  int           gaz;
  float         temp;
  float         vib;
};

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
Adafruit_MPU6050 mpu6050;
Adafruit_MPU6050 mpu6050Robinet;
DHT dht22(PIN_CAPTEUR_DHT, DHT22);
Servo servoPorte;
Servo servoFenetre;
Servo servoRobinet;

MesuresCapteurs dernieresMesures = {0.0f, 0.0f, 0, 0, 0, 24.0f, true, 0};

SemaphoreHandle_t mutexMesures;
SemaphoreHandle_t semSonnette;
QueueHandle_t     fileAlertes;
QueueHandle_t     fileMqttEvents;

volatile bool etatGazActif = false;
volatile bool fenetreOuverte = false;
volatile bool robinetOuvert = false;
bool mpuFenetreOk = false;
bool mpuRobinetOk = false;
unsigned long compteurEvenements = 0;
uint16_t idDemarrage = 0;
int etatLampes[NB_LAMPES] = {1, 0, 0, 0, 1};
bool ntpLance = false;

uint64_t maintenantMs() {
  struct timeval tv;
  gettimeofday(&tv, nullptr);
  if (tv.tv_sec > 1700000000L) {
    return (uint64_t)tv.tv_sec * 1000ULL + (uint64_t)(tv.tv_usec / 1000);
  }
  return (uint64_t)millis();
}

bool definirLampe(const char* nom, bool allumee) {
  for (int i = 0; i < NB_LAMPES; i++) {
    if (strcmp(nom, NOMS_LAMPES[i]) == 0) {
      etatLampes[i] = allumee ? 1 : 0;
      digitalWrite(PINS_LAMPES[i], allumee ? HIGH : LOW);
      return true;
    }
  }
  return false;
}

void definirFenetre(bool ouvrir) {
  fenetreOuverte = ouvrir;
  servoFenetre.write(ouvrir ? 90 : 0);
  Serial.println(ouvrir ? "[FENETRE] Ouverte" : "[FENETRE] Fermee");
}

void definirRobinet(bool ouvrir) {
  robinetOuvert = ouvrir;
  servoRobinet.write(ouvrir ? 90 : 0);
  digitalWrite(PIN_LED_EAU, ouvrir ? HIGH : LOW);
  Serial.println(ouvrir ? "[ROBINET] Ouvert (eau ON)" : "[ROBINET] Ferme (eau OFF)");
}

String extraireCmd(const String& texte) {
  String cmd = texte;
  if (texte.startsWith("{")) {
    StaticJsonDocument<256> doc;
    if (deserializeJson(doc, texte) == DeserializationError::Ok) {
      cmd = doc["cmd"] | "fermer";
    } else {
      cmd = "fermer";
    }
  }
  return cmd;
}

const char* nomTypeAlerte(TypeAlerte t) {
  switch (t) {
    case ALERTE_FRAPPE:     return "frappe";
    case ALERTE_SONNETTE:   return "sonnette";
    case ALERTE_GAZ:        return "gaz";
    case ALERTE_INCENDIE:   return "incendie";
    case ALERTE_EFFRACTION: return "choc";
    default:                return "inconnu";
  }
}

const char* niveauAlerte(TypeAlerte t) {
  if (t == ALERTE_GAZ || t == ALERTE_INCENDIE || t == ALERTE_EFFRACTION) return "haut";
  return "info";
}

const char* nomClasseIa(int c) {
  switch (c) {
    case 1:  return "frappe";
    case 2:  return "effraction";
    default: return "normal";
  }
}

int extraireFeaturesEtPredire(const float* bufVib, const float* bufSon,
                              int head, int taille, float outRaw[RF_N_FEATURES]) {
  float sumVib2 = 0.0f;
  float vibPeak = 0.0f;
  float sumSon2 = 0.0f;
  int nImpulses = 0;
  int nAbove = 0;
  bool prevAbove = false;

  for (int i = 0; i < taille; i++) {
    int idx = (head + i) % taille;
    float v = bufVib[idx];
    float av = fabsf(v);
    float s = bufSon[idx];

    sumVib2 += v * v;
    if (av > vibPeak) vibPeak = av;
    sumSon2 += s * s;

    bool above = (av > IA_SEUIL_IMPULSION);
    if (above) {
      nAbove++;
      if (i == 0 || !prevAbove) nImpulses++;
    }
    prevAbove = above;
  }

  float vibRms = sqrtf(sumVib2 / static_cast<float>(taille));
  float crestFactor = vibPeak / (vibRms + 1e-6f);
  float soundEnergy = sumSon2 / static_cast<float>(taille);
  float durAboveThresh = static_cast<float>(nAbove) / static_cast<float>(taille);

  outRaw[0] = vibRms;
  outRaw[1] = vibPeak;
  outRaw[2] = crestFactor;
  outRaw[3] = static_cast<float>(nImpulses);
  outRaw[4] = soundEnergy;
  outRaw[5] = durAboveThresh;

  return rf_predict_raw(outRaw);
}

void IRAM_ATTR gererInterruptionSonnette() {
  BaseType_t reveilUrgent = pdFALSE;
  xSemaphoreGiveFromISR(semSonnette, &reveilUrgent);
  if (reveilUrgent == pdTRUE) {
    portYIELD_FROM_ISR();
  }
}

int medianeTrois(int a, int b, int c) {
  if (a > b) { int t = a; a = b; b = t; }
  if (b > c) { b = c; }
  return (a > b) ? a : b;
}

void declencherAlerte(TypeAlerte code, const MesuresCapteurs& m) {
  int val = static_cast<int>(code);
  xQueueSend(fileAlertes, &val, 0);

  EvenementMqtt ev = {code, maintenantMs(), m.niveau_gaz, m.temperature_c, m.vibration_rms};
  xQueueSend(fileMqttEvents, &ev, 0);
}

void receptionMqtt(char* topic, byte* message, unsigned int taille) {
  String texte;
  texte.reserve(taille + 1);
  for (unsigned int i = 0; i < taille; i++) {
    texte += static_cast<char>(message[i]);
  }
  texte.trim();

  if (strcmp(topic, TOPIC_SERRURE) == 0) {
    String cmd = extraireCmd(texte);
    if (cmd.equalsIgnoreCase("ouvrir")) {
      servoPorte.write(90);
      Serial.println("[SERRURE] Ouverture");
    } else {
      servoPorte.write(0);
      Serial.println("[SERRURE] Fermee");
    }
    return;
  }

  if (strcmp(topic, TOPIC_FENETRE_CMD) == 0) {
    String cmd = extraireCmd(texte);
    definirFenetre(cmd.equalsIgnoreCase("ouvrir"));
    return;
  }

  if (strcmp(topic, TOPIC_ROBINET_CMD) == 0) {
    String cmd = extraireCmd(texte);
    definirRobinet(cmd.equalsIgnoreCase("ouvrir"));
    return;
  }

  if (strcmp(topic, TOPIC_LAMPES_CMD) == 0) {
    StaticJsonDocument<256> doc;
    if (deserializeJson(doc, texte) == DeserializationError::Ok) {
      for (int i = 0; i < NB_LAMPES; i++) {
        if (!doc[NOMS_LAMPES[i]].isNull()) {
          definirLampe(NOMS_LAMPES[i], doc[NOMS_LAMPES[i]].as<int>() != 0);
          Serial.print("[LAMPE] ");
          Serial.print(NOMS_LAMPES[i]);
          Serial.println(etatLampes[i] ? " allumee" : " eteinte");
        }
      }
    }
    return;
  }

  if (strcmp(topic, TOPIC_MODELE) == 0) {
    StaticJsonDocument<512> doc;
    if (deserializeJson(doc, texte) == DeserializationError::Ok) {
      const char* version = doc["version"] | "?";
      float f1 = doc["f1"] | 0.0f;
      Serial.print("[MODELE] version ");
      Serial.print(version);
      Serial.print(" recue du Fog (F1 ");
      Serial.print(f1, 4);
      Serial.println(")");
    }
    return;
  }
}

void tacheAcquisition(void* params) {
  (void)params;
  TickType_t dernierReveil = xTaskGetTickCount();

  int historiqueSon[3] = {0, 0, 0};
  int historiqueGaz[3] = {0, 0, 0};
  int index = 0;

  static float bufVib[IA_TAILLE_FENETRE] = {0.0f};
  static float bufSon[IA_TAILLE_FENETRE] = {0.0f};
  int bufHead = 0;
  int nbEchantillons = 0;
  int derniereClasseIa = 0;
  float dernierVibRms = 0.0f;
  unsigned long dernierIaMs = 0;

  unsigned long dernierDht = 0;
  unsigned long dernierChocMs = 0;
  float derniereTempValide = 24.0f;
  bool dhtOk = true;

  for (;;) {
    sensors_event_t acc, gyro, tempEvent;
    bool lectureMpuOk = mpuFenetreOk && mpu6050.getEvent(&acc, &gyro, &tempEvent);
    float vibNet = 0.0f;
    if (lectureMpuOk) {
      float normeAcc = sqrtf(
        acc.acceleration.x * acc.acceleration.x +
        acc.acceleration.y * acc.acceleration.y +
        acc.acceleration.z * acc.acceleration.z
      );
      vibNet = fabsf(normeAcc - 9.81f);
    }

    sensors_event_t accRob, gyroRob, tempRob;
    bool lectureMpuRobinetOk = mpuRobinetOk && mpu6050Robinet.getEvent(&accRob, &gyroRob, &tempRob);
    float vibRobinet = 0.0f;
    if (lectureMpuRobinetOk) {
      float normeRob = sqrtf(
        accRob.acceleration.x * accRob.acceleration.x +
        accRob.acceleration.y * accRob.acceleration.y +
        accRob.acceleration.z * accRob.acceleration.z
      );
      vibRobinet = fabsf(normeRob - 9.81f);
    }

    historiqueSon[index] = analogRead(PIN_CAPTEUR_SON);
    historiqueGaz[index] = analogRead(PIN_CAPTEUR_GAZ);
    index = (index + 1) % 3;

    int sonNet  = medianeTrois(historiqueSon[0], historiqueSon[1], historiqueSon[2]);
    int gazNet  = medianeTrois(historiqueGaz[0], historiqueGaz[1], historiqueGaz[2]);
    int pirEtat = digitalRead(PIN_CAPTEUR_PIR);

    bufVib[bufHead] = vibNet;
    bufSon[bufHead] = static_cast<float>(sonNet) / 4095.0f;
    bufHead = (bufHead + 1) % IA_TAILLE_FENETRE;
    if (nbEchantillons < IA_TAILLE_FENETRE) {
      nbEchantillons++;
    }

    unsigned long maintenant = millis();
    if (maintenant - dernierDht >= PERIODE_DHT_MS || dernierDht == 0) {
      dernierDht = maintenant;
      float t = dht22.readTemperature();
      if (!isnan(t)) {
        derniereTempValide = t;
        dhtOk = true;
      } else {
        dhtOk = false;
      }
    }

    bool nouvellePrediction = false;
    float featuresIa[RF_N_FEATURES] = {0.0f};
    if (nbEchantillons >= IA_TAILLE_FENETRE && (maintenant - dernierIaMs >= PERIODE_IA_MS)) {
      dernierIaMs = maintenant;
      derniereClasseIa = extraireFeaturesEtPredire(bufVib, bufSon, bufHead, IA_TAILLE_FENETRE, featuresIa);
      dernierVibRms = featuresIa[0];
      nouvellePrediction = true;
    }

    float vibAffichee = (nbEchantillons >= IA_TAILLE_FENETRE) ? dernierVibRms : vibNet;
    MesuresCapteurs m = {vibAffichee, vibRobinet, sonNet, pirEtat, gazNet, derniereTempValide,
                         lectureMpuOk && lectureMpuRobinetOk && dhtOk, derniereClasseIa};

    if (xSemaphoreTake(mutexMesures, pdMS_TO_TICKS(20)) == pdTRUE) {
      dernieresMesures = m;
      xSemaphoreGive(mutexMesures);
    }

    if (nouvellePrediction && (maintenant - dernierChocMs >= ANTI_REBOND_CHOC_MS)) {
      if (derniereClasseIa == 2 || derniereClasseIa == 1) {
        dernierChocMs = maintenant;
        Serial.printf("[IA] classe=%s (rms=%.2f peak=%.2f crest=%.2f imp=%.0f son_e=%.4f dur=%.2f)\n",
                      nomClasseIa(derniereClasseIa),
                      featuresIa[0], featuresIa[1], featuresIa[2],
                      featuresIa[3], featuresIa[4], featuresIa[5]);
        declencherAlerte(derniereClasseIa == 2 ? ALERTE_EFFRACTION : ALERTE_FRAPPE, m);
      }
    }

    vTaskDelayUntil(&dernierReveil, pdMS_TO_TICKS(PERIODE_ACQ_MS));
  }
}

void tacheAnalyse(void* params) {
  (void)params;
  TickType_t dernierReveil = xTaskGetTickCount();

  int lecturesGazEleve = 0;
  unsigned long debutRetourNormalGaz = 0;
  unsigned long dernierFeuMs = 0;

  for (;;) {
    MesuresCapteurs copie = {0.0f, 0.0f, 0, 0, 0, 24.0f, true, 0};
    if (xSemaphoreTake(mutexMesures, pdMS_TO_TICKS(20)) == pdTRUE) {
      copie = dernieresMesures;
      xSemaphoreGive(mutexMesures);
    }

    unsigned long maintenant = millis();

    if (copie.niveau_gaz > SEUIL_GAZ_ALERTE) {
      lecturesGazEleve++;
      debutRetourNormalGaz = 0;
      if (lecturesGazEleve >= 3 && !etatGazActif) {
        etatGazActif = true;
        declencherAlerte(ALERTE_GAZ, copie);
      }
    } else {
      lecturesGazEleve = 0;
      if (etatGazActif && copie.niveau_gaz < SEUIL_GAZ_REPOS) {
        if (debutRetourNormalGaz == 0) {
          debutRetourNormalGaz = maintenant;
        } else if (maintenant - debutRetourNormalGaz >= DUREE_HYSTERESIS_MS) {
          etatGazActif = false;
          debutRetourNormalGaz = 0;
          digitalWrite(PIN_VENTILATEUR, LOW);
          digitalWrite(PIN_LED_ROUGE, LOW);
          digitalWrite(PIN_VIBREUR, LOW);
          Serial.println("[GAZ] Retour normal 60 s -> ventilateur arrete");
        }
      } else {
        debutRetourNormalGaz = 0;
      }
    }

    if (copie.temperature_c >= SEUIL_FEU_TEMP && (maintenant - dernierFeuMs >= ANTI_REBOND_FEU_MS)) {
      dernierFeuMs = maintenant;
      declencherAlerte(ALERTE_INCENDIE, copie);
    }

    vTaskDelayUntil(&dernierReveil, pdMS_TO_TICKS(500));
  }
}

void tacheAlertes(void* params) {
  (void)params;
  int alerteRecue = 0;
  unsigned long dernierClignotementGaz = 0;
  bool ledGazAllumee = false;

  for (;;) {
    if (xSemaphoreTake(semSonnette, 0) == pdTRUE) {
      Serial.println("[ALERTE] Sonnette");
      MesuresCapteurs copie = {0.0f, 0.0f, 0, 0, 0, 24.0f, true, 0};
      if (xSemaphoreTake(mutexMesures, pdMS_TO_TICKS(20)) == pdTRUE) {
        copie = dernieresMesures;
        xSemaphoreGive(mutexMesures);
      }
      EvenementMqtt ev = {ALERTE_SONNETTE, maintenantMs(), copie.niveau_gaz, copie.temperature_c, copie.vibration_rms};
      xQueueSend(fileMqttEvents, &ev, 0);

      digitalWrite(PIN_VIBREUR, HIGH);
      for (int i = 0; i < 4; i++) {
        digitalWrite(PIN_LED_VERT, HIGH);
        vTaskDelay(pdMS_TO_TICKS(150));
        digitalWrite(PIN_LED_VERT, LOW);
        vTaskDelay(pdMS_TO_TICKS(150));
      }
      digitalWrite(PIN_VIBREUR, LOW);
    }

    if (xQueueReceive(fileAlertes, &alerteRecue, pdMS_TO_TICKS(20)) == pdTRUE) {
      switch (alerteRecue) {
        case ALERTE_FRAPPE:
          Serial.println("[ALERTE] Frappe");
          for (int i = 0; i < 2; i++) {
            digitalWrite(PIN_LED_VERT, HIGH);
            digitalWrite(PIN_VIBREUR, HIGH);
            vTaskDelay(pdMS_TO_TICKS(120));
            digitalWrite(PIN_LED_VERT, LOW);
            digitalWrite(PIN_VIBREUR, LOW);
            vTaskDelay(pdMS_TO_TICKS(120));
          }
          break;

        case ALERTE_GAZ:
          Serial.println("[ALERTE] Gaz -> ventilateur ON");
          digitalWrite(PIN_VENTILATEUR, HIGH);
          ledGazAllumee = true;
          dernierClignotementGaz = millis();
          digitalWrite(PIN_LED_ROUGE, HIGH);
          digitalWrite(PIN_VIBREUR, HIGH);
          break;

        case ALERTE_INCENDIE:
          Serial.println("[ALERTE] Incendie -> ventilateur OFF");
          digitalWrite(PIN_VENTILATEUR, LOW);
          for (int i = 0; i < 4; i++) {
            digitalWrite(PIN_LED_ROUGE, HIGH);
            vTaskDelay(pdMS_TO_TICKS(100));
            digitalWrite(PIN_LED_ROUGE, LOW);
            vTaskDelay(pdMS_TO_TICKS(100));
          }
          break;

        case ALERTE_EFFRACTION:
          Serial.println("[ALERTE] Choc violent");
          for (int i = 0; i < 2; i++) {
            digitalWrite(PIN_LED_ROUGE, HIGH);
            digitalWrite(PIN_VIBREUR, HIGH);
            vTaskDelay(pdMS_TO_TICKS(150));
            digitalWrite(PIN_LED_ROUGE, LOW);
            digitalWrite(PIN_VIBREUR, LOW);
            vTaskDelay(pdMS_TO_TICKS(100));
          }
          break;

        default:
          break;
      }
    }

    if (etatGazActif) {
      unsigned long maintenant = millis();
      if (maintenant - dernierClignotementGaz >= 500UL) {
        dernierClignotementGaz = maintenant;
        ledGazAllumee = !ledGazAllumee;
        digitalWrite(PIN_LED_ROUGE, ledGazAllumee ? HIGH : LOW);
        digitalWrite(PIN_VIBREUR, ledGazAllumee ? HIGH : LOW);
      }
    } else if (ledGazAllumee) {
      ledGazAllumee = false;
      digitalWrite(PIN_LED_ROUGE, LOW);
      digitalWrite(PIN_VIBREUR, LOW);
    }
  }
}

void tacheCommunication(void* params) {
  (void)params;
  unsigned long dernierEnvoiTelemetrie = 0;
  unsigned long dernierEssaiMqtt = 0;
  unsigned long dernierEssaiWifi = 0;
  bool wifiAffiche = false;
  char mqttClientId[40];
  snprintf(mqttClientId, sizeof(mqttClientId), "lumiguard-esp32-eq04-%04X", idDemarrage);

  String ligneSerie = "";

  for (;;) {
    if (WiFi.status() == WL_CONNECTED) {
      if (!wifiAffiche) {
        wifiAffiche = true;
        Serial.print("[WIFI] Connecte, IP ");
        Serial.println(WiFi.localIP());
      }
      if (!ntpLance) {
        configTime(0, 0, "pool.ntp.org", "time.nist.gov");
        ntpLance = true;
        Serial.println("[NTP] synchronisation de l'heure");
      }
      if (!mqttClient.connected() && (millis() - dernierEssaiMqtt >= 3000UL)) {
        dernierEssaiMqtt = millis();
        if (mqttClient.connect(mqttClientId, TOPIC_STATUT, 1, true, "offline")) {
          mqttClient.publish(TOPIC_STATUT, "online", true);
          mqttClient.subscribe(TOPIC_SERRURE, 1);
          mqttClient.subscribe(TOPIC_FENETRE_CMD, 1);
          mqttClient.subscribe(TOPIC_ROBINET_CMD, 1);
          mqttClient.subscribe(TOPIC_LAMPES_CMD, 1);
          mqttClient.subscribe(TOPIC_MODELE, 1);
          Serial.println("[MQTT] Connecte");
        } else {
          Serial.print("[MQTT] Echec de connexion, code ");
          Serial.println(mqttClient.state());
        }
      }

      if (mqttClient.connected()) {
        mqttClient.loop();

        EvenementMqtt ev;
        // the event leaves the queue only once publish() succeeded
        while (xQueuePeek(fileMqttEvents, &ev, 0) == pdTRUE) {
          char payload[256];
          snprintf(payload, sizeof(payload),
                   "{\"id\":\"ev-%04X-%04lu\",\"ts\":%llu,\"type\":\"%s\",\"niveau\":\"%s\","
                   "\"gaz\":%d,\"temp\":%.1f,\"vib\":%.2f}",
                   idDemarrage, compteurEvenements + 1, (unsigned long long)ev.ts_ms,
                   nomTypeAlerte(ev.type), niveauAlerte(ev.type), ev.gaz, ev.temp, ev.vib);
          if (!mqttClient.publish(TOPIC_EVENEMENTS, payload)) break;
          xQueueReceive(fileMqttEvents, &ev, 0);
          compteurEvenements++;
          Serial.print("[EVENEMENT] ");
          Serial.println(payload);
        }
      }
    } else {
      wifiAffiche = false;
      if (millis() - dernierEssaiWifi >= 15000UL) {
        dernierEssaiWifi = millis();
        Serial.println("[WIFI] Pas encore connecte -> nouvel essai (canal 6)");
        WiFi.disconnect(false);
        WiFi.begin(WIFI_SSID, WIFI_PASS, 6);
      }
    }

    while (Serial.available()) {
      char c = static_cast<char>(Serial.read());
      if (c == '\n' || c == '\r') {
        ligneSerie.trim();
        if (ligneSerie.startsWith("lampe ")) {
          int sp = ligneSerie.indexOf(' ', 6);
          if (sp > 0) {
            String nom = ligneSerie.substring(6, sp);
            String etat = ligneSerie.substring(sp + 1);
            if (definirLampe(nom.c_str(), etat.equalsIgnoreCase("on"))) {
              Serial.println("[LAMPE] " + nom + (etat.equalsIgnoreCase("on") ? " allumee" : " eteinte"));
            } else {
              Serial.println("[LAMPE] piece inconnue : " + nom);
            }
          }
        }
        ligneSerie = "";
      } else if (ligneSerie.length() < 60) {
        ligneSerie += c;
      }
    }

    if (millis() - dernierEnvoiTelemetrie >= 1000UL) {
      dernierEnvoiTelemetrie = millis();

      MesuresCapteurs copie = {0.0f, 0.0f, 0, 0, 0, 24.0f, true, 0};
      if (xSemaphoreTake(mutexMesures, pdMS_TO_TICKS(20)) == pdTRUE) {
        copie = dernieresMesures;
        xSemaphoreGive(mutexMesures);
      }

      char trame[640];
      snprintf(trame, sizeof(trame),
               "{\"ts\":%llu,\"vib_rms\":%.2f,\"vib_fenetre\":%.2f,\"vib_robinet\":%.2f,"
               "\"son\":%d,\"pir\":%d,\"gaz\":%d,\"temp\":%.1f,"
               "\"mode\":\"maison\",\"capteur_ok\":%s,\"ia_classe\":\"%s\","
               "\"fenetre\":\"%s\",\"robinet\":\"%s\","
               "\"lampes\":{\"cuisine\":%d,\"salle_de_bain\":%d,\"chambre1\":%d,\"chambre2\":%d,\"hall\":%d}}",
               (unsigned long long)maintenantMs(), copie.vibration_rms, copie.vibration_rms, copie.vibration_robinet,
               copie.niveau_son, copie.mouvement_pir, copie.niveau_gaz, copie.temperature_c,
               copie.donnees_valides ? "true" : "false",
               nomClasseIa(copie.classe_ia),
               fenetreOuverte ? "ouverte" : "fermee",
               robinetOuvert ? "ouvert" : "ferme",
               etatLampes[0], etatLampes[1], etatLampes[2], etatLampes[3], etatLampes[4]);
      Serial.print("[TELEMETRIE] ");
      Serial.println(trame);

      if (mqttClient.connected()) {
        mqttClient.publish(TOPIC_TELEMETRIE, trame);
      }
    }

    vTaskDelay(pdMS_TO_TICKS(100));
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_CAPTEUR_PIR, INPUT);
  pinMode(PIN_BOUTON_PORTE, INPUT_PULLUP);
  pinMode(PIN_LED_VERT, OUTPUT);
  pinMode(PIN_LED_ROUGE, OUTPUT);
  pinMode(PIN_VIBREUR, OUTPUT);
  pinMode(PIN_VENTILATEUR, OUTPUT);
  pinMode(PIN_LED_EAU, OUTPUT);
  digitalWrite(PIN_LED_EAU, LOW);
  for (int i = 0; i < NB_LAMPES; i++) {
    pinMode(PINS_LAMPES[i], OUTPUT);
    digitalWrite(PINS_LAMPES[i], etatLampes[i] ? HIGH : LOW);
  }
  idDemarrage = static_cast<uint16_t>(esp_random() & 0xFFFF);

  servoPorte.attach(PIN_SERVO_SERRURE);
  servoPorte.write(0);
  servoFenetre.attach(PIN_SERVO_FENETRE);
  servoFenetre.write(0);
  servoRobinet.attach(PIN_SERVO_ROBINET);
  servoRobinet.write(0);

  Wire.begin();
  mpuFenetreOk = mpu6050.begin(ADDR_MPU_FENETRE);
  mpuRobinetOk = mpu6050Robinet.begin(ADDR_MPU_ROBINET);
  Serial.println(mpuFenetreOk ? "[MPU6050] Fenetre (0x68) OK" : "[MPU6050] Fenetre (0x68) ERREUR");
  Serial.println(mpuRobinetOk ? "[MPU6050] Robinet (0x69) OK" : "[MPU6050] Robinet (0x69) ERREUR");
  Serial.println("[IA] Modele Random Forest charge (model_rf.h, 8 arbres, 6 features, 3 classes)");
  dht22.begin();

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS, 6);
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  mqttClient.setBufferSize(896);
  mqttClient.setCallback(receptionMqtt);

  mutexMesures   = xSemaphoreCreateMutex();
  semSonnette    = xSemaphoreCreateBinary();
  fileAlertes    = xQueueCreate(10, sizeof(int));
  fileMqttEvents = xQueueCreate(32, sizeof(EvenementMqtt));

  attachInterrupt(digitalPinToInterrupt(PIN_BOUTON_PORTE), gererInterruptionSonnette, FALLING);

  xTaskCreatePinnedToCore(tacheAlertes,       "Alertes", 4096, nullptr, 4, nullptr, 1);
  xTaskCreatePinnedToCore(tacheAcquisition,   "Acquis",  4096, nullptr, 3, nullptr, 1);
  xTaskCreatePinnedToCore(tacheAnalyse,       "Analyse", 4096, nullptr, 2, nullptr, 1);
  xTaskCreatePinnedToCore(tacheCommunication, "MQTT",    4096, nullptr, 1, nullptr, 0);
}

void loop() {
  vTaskDelay(pdMS_TO_TICKS(1000));
}
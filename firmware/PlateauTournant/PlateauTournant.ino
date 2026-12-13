/*
  PLATEAU TOURNANT photo / scan 3D  –  github.com/jcab41-sys/plateau-tournant

  Carte    : ESP32-C3 SuperMini
  Moteur   : 28BYJ-48 + carte ULN2003, réduction 20/80 (1:4)
  Écran    : TFT couleur 1,8" 128x160 ST7735 (SPI, à l'horizontale)
  Commandes: touche TTP223, potentiomètre B10K, page web (Wi-Fi)
  Photos   : déclenchement du téléphone en Bluetooth (télécommande "volume +")

  Branchements :
    ULN2003  IN1->5  IN2->10  IN3->20  IN4->21   + -> 5V   - -> GND
    Écran    SCL->4  SDA->6  CS->7  DC->8  RES->2  BL->3V3  VCC->3V3  GND->GND
    TTP223   I/O->3  VCC->3V3  GND->GND
    Potar    curseur->0, extrémités 3V3 et GND
    Accu     pont 100k/100k : OUT+ du TP4056 -> 100k -> GPIO1 -> 100k -> GND

  Arduino IDE : carte "ESP32C3 Dev Module", USB CDC On Boot "Enabled",
                Partition Scheme "Minimal SPIFFS (1.9MB APP with OTA)"
  Bibliothèques : "Adafruit ST7735 and ST7789 Library" (+ "Adafruit GFX Library"),
                  "U8g2_for_Adafruit_GFX" (olikraus), "NimBLE-Arduino" (h2zero, 2.x)
*/

#define VERSION "1.1.1"

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <HTTPClient.h>
#include <HTTPUpdate.h>
#include <WiFiClientSecure.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7735.h>
#include <U8g2_for_Adafruit_GFX.h>
#include <NimBLEDevice.h>
#include <NimBLEHIDDevice.h>
#include "esp_timer.h"
#include "page_web.h"

// ------------------------------------------------------------------ broches
const int PIN_BOB[4] = {5, 10, 20, 21};
#define PIN_TFT_SCK  4
#define PIN_TFT_MOSI 6
#define PIN_TFT_CS   7
#define PIN_TFT_DC   8
#define PIN_TFT_RST  2
#define PIN_TOUCHE   3
#define PIN_POT      0
#define PIN_ACCU     1

#define URL_VERSION "https://raw.githubusercontent.com/jcab41-sys/plateau-tournant/main/firmware/version.json"
#define URL_BIN     "https://raw.githubusercontent.com/jcab41-sys/plateau-tournant/main/firmware/PlateauTournant.bin"

// ------------------------------------------------------------------ réglages
enum Mode { M_VIDEO = 0, M_ARRET, M_ROULANT, M_INTERVALLE, NB_MODES };
const char* NOM_MODE[NB_MODES] = {"Vidéo", "Arrêt photo", "Photo en roulant", "Intervalle"};
const int CHOIX_PHOTOS[] = {8, 12, 16, 18, 24, 36, 48, 72, 90, 120};
const int NB_CHOIX = sizeof(CHOIX_PHOTOS) / sizeof(int);

struct Reglages {
  int mode = M_ARRET;
  int vitesse = 60;          // % (100 = le plus vite)
  int photos = 36;           // photos par tour
  int tours = 1;             // nombre de tours (0 = sans fin, vidéo/intervalle)
  int pauseAvant = 600;      // ms : stabilisation avant la photo (arrêt photo)
  int pauseApres = 800;      // ms : le téléphone enregistre la photo
  int intervalle = 3;        // s : mode intervalle
  int sens = 1;              // 1 = sens horaire, -1 = anti-horaire
  int pasParTour = 16304;    // pas (demi-pas) pour un tour de plateau : 4076 x 4
  int periodeMin = 1200;     // µs entre deux pas au plus vite
  int ecranOnglet = 0;       // 0 = BLACKTAB, 1 = GREENTAB, 2 = REDTAB
  int ecranRot = 1;          // 1 ou 3 (écran retourné)
  bool majAuto = true;
  bool pasEntier = true;     // 2 bobines toujours alimentées : plus de force (même vitesse)
  String ssid = "", mdp = "";
} R;
Preferences prefs;

// ------------------------------------------------------------------ état
volatile int32_t pos = 0;              // position en pas
volatile int32_t pasRestants = 0;      // 0 = arrêt, -1 = sans fin
volatile int sensCourant = 1;
volatile uint32_t periode = 3000;      // µs
volatile uint32_t periodeCible = 3000;
volatile bool enMouvement = false;
volatile int phase = 0;
esp_timer_handle_t minuterie;

bool enCours = false;          // une séquence est lancée
int photoNum = 0, photoTotal = 0;
int32_t prochainDeclenche = 0;
uint32_t tProchain = 0;
int etape = 0;                 // machine à états du mode arrêt photo
uint32_t tEtape = 0;
int32_t posDepart = 0;
String message = "";
uint32_t tMessage = 0;
bool bleConnecte = false;
int accuPct = -1;
float accuV = 0;

// ------------------------------------------------------------------ moteur
const uint8_t SEQ[8][4] = {{1,0,0,0},{1,1,0,0},{0,1,0,0},{0,1,1,0},{0,0,1,0},{0,0,1,1},{0,0,0,1},{1,0,0,1}};

void bobines(bool on) {
  for (int i = 0; i < 4; i++) digitalWrite(PIN_BOB[i], on ? SEQ[phase][i] : 0);
}

void tic(void*) {
  if (!enMouvement) return;
  int inc = R.pasEntier ? 2 : 1;
  if (inc == 2) phase = ((phase | 1) + 2 * sensCourant + 8) & 7;   // phases à 2 bobines
  else phase = (phase + sensCourant + 8) & 7;
  for (int i = 0; i < 4; i++) digitalWrite(PIN_BOB[i], SEQ[phase][i]);
  pos += sensCourant * inc;
  if (pasRestants > 0) {
    int32_t r = pasRestants - inc;
    if (r <= 0) { pasRestants = 0; enMouvement = false; return; }
    pasRestants = r;
  }
  // rampe douce : la période se rapproche de la cible de 2 % à chaque pas
  uint32_t p = periode, pc = periodeCible;
  if (p > pc) p = max<uint32_t>(pc, p - max<uint32_t>(1, p / 50));
  else if (p < pc) p = min<uint32_t>(pc, p + max<uint32_t>(1, p / 50));
  // ralentir en fin de déplacement
  if (pasRestants > 0 && pasRestants < 150) p = max(p, (uint32_t)(R.periodeMin + (150 - pasRestants) * 12));
  periode = p;
  esp_timer_start_once(minuterie, (uint64_t)periode * inc);
}

uint32_t periodeVitesse(int v) {
  // 100 % -> periodeMin ; 1 % -> environ 10 min par tour
  v = constrain(v, 1, 100);
  float lent = 600e6f / R.pasParTour;
  float rapide = R.periodeMin;
  return (uint32_t)(rapide * powf(lent / rapide, (100 - v) / 99.0f));
}

void demarrerMoteur(int32_t nbPas, uint32_t perCible) {
  esp_timer_stop(minuterie);
  sensCourant = R.sens;
  periodeCible = perCible;
  periode = max<uint32_t>(perCible, 4000);       // démarre doucement
  pasRestants = nbPas;
  enMouvement = true;
  bobines(true);
  esp_timer_start_once(minuterie, periode);
}

void arreterMoteur() {
  enMouvement = false;
  esp_timer_stop(minuterie);
  pasRestants = 0;
  delay(5);
  bobines(false);                                 // économise l'accu, le moteur ne chauffe pas
}

float angle() {
  int32_t p = (pos - posDepart) * R.sens;
  float a = fmodf((float)p * 360.0f / R.pasParTour, 360.0f);
  return a < 0 ? a + 360 : a;
}

// ------------------------------------------------------------------ Bluetooth (télécommande photo)
NimBLEHIDDevice* hid;
NimBLECharacteristic* entree;
const uint8_t RAPPORT[] = {
  0x05, 0x0C, 0x09, 0x01, 0xA1, 0x01, 0x85, 0x01,
  0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x02,
  0x09, 0xE9, 0x09, 0xEA, 0x81, 0x02,             // volume +, volume -
  0x95, 0x06, 0x81, 0x03, 0xC0
};
class RappelsServeur : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer* s, NimBLEConnInfo& info) override { bleConnecte = true; }
  void onDisconnect(NimBLEServer* s, NimBLEConnInfo& info, int raison) override {
    bleConnecte = false; NimBLEDevice::startAdvertising(); }
};

void bleDemarrer() {
  NimBLEDevice::init("Plateau Photo");
  NimBLEDevice::setSecurityAuth(true, false, false);    // appairage simple, mémorisé
  NimBLEServer* srv = NimBLEDevice::createServer();
  srv->setCallbacks(new RappelsServeur());
  hid = new NimBLEHIDDevice(srv);
  hid->setManufacturer("JCharles");
  hid->setPnp(0x02, 0xe502, 0xa111, 0x0210);
  hid->setHidInfo(0x00, 0x01);
  hid->setReportMap((uint8_t*)RAPPORT, sizeof(RAPPORT));
  entree = hid->getInputReport(1);
  hid->startServices();
  NimBLEAdvertising* pub = NimBLEDevice::getAdvertising();
  pub->setAppearance(0x03C1);
  pub->addServiceUUID(hid->getHidService()->getUUID());
  pub->setName("Plateau Photo");
  pub->start();
}

void declencher() {
  if (!bleConnecte) { message = "Téléphone non relié"; tMessage = millis(); return; }
  uint8_t appui = 0x01, relache = 0x00;
  entree->setValue(&appui, 1); entree->notify();
  delay(60);
  entree->setValue(&relache, 1); entree->notify();
}

// ------------------------------------------------------------------ séquences
void lancer() {
  posDepart = pos;
  photoNum = 0;
  enCours = true;
  message = "";
  switch (R.mode) {
    case M_VIDEO:
      demarrerMoteur(R.tours > 0 ? (int32_t)R.tours * R.pasParTour : -1, periodeVitesse(R.vitesse));
      break;
    case M_ARRET:
      photoTotal = R.photos * max(1, R.tours);
      etape = 0; tEtape = millis();
      break;
    case M_ROULANT:
      photoTotal = R.photos * max(1, R.tours);
      prochainDeclenche = 0;
      demarrerMoteur((int32_t)max(1, R.tours) * R.pasParTour, periodeVitesse(R.vitesse));
      break;
    case M_INTERVALLE:
      photoTotal = 0;
      tProchain = millis();
      demarrerMoteur(R.tours > 0 ? (int32_t)R.tours * R.pasParTour : -1, periodeVitesse(R.vitesse));
      break;
  }
}

void stopper(const char* msg = "Arrêté") {
  arreterMoteur();
  enCours = false;
  message = msg; tMessage = millis();
}

void suivreSequence() {
  if (!enCours) return;
  int32_t fait = (pos - posDepart) * R.sens;
  switch (R.mode) {
    case M_VIDEO:
      if (!enMouvement) stopper("Terminé");
      break;
    case M_ARRET:
      // 0 = stabilisation, 1 = photo prise / attente, 2 = déplacement
      if (etape == 0 && millis() - tEtape >= (uint32_t)R.pauseAvant) {
        declencher(); photoNum++; etape = 1; tEtape = millis();
      } else if (etape == 1 && millis() - tEtape >= (uint32_t)R.pauseApres) {
        if (photoNum >= photoTotal) {   // revient exactement au départ
          int32_t reste = (int32_t)photoTotal * R.pasParTour / R.photos - fait;
          if (reste > 0) { demarrerMoteur(reste, R.periodeMin); etape = 3; } else stopper("Terminé");
        } else {
          int32_t cible = (int32_t)((int64_t)photoNum * R.pasParTour / R.photos);
          demarrerMoteur(max<int32_t>(1, cible - fait), R.periodeMin);
          etape = 2;
        }
      } else if (etape == 2 && !enMouvement) {
        etape = 0; tEtape = millis();
      } else if (etape == 3 && !enMouvement) stopper("Terminé");
      break;
    case M_ROULANT: {
      int32_t cible = (int32_t)((int64_t)photoNum * R.pasParTour / R.photos);
      if (photoNum < photoTotal && fait >= cible) { declencher(); photoNum++; }
      if (!enMouvement) stopper("Terminé");
      break;
    }
    case M_INTERVALLE:
      if (millis() >= tProchain) { declencher(); photoNum++; tProchain = millis() + R.intervalle * 1000UL; }
      if (!enMouvement) stopper("Terminé");
      break;
  }
}

// ------------------------------------------------------------------ sauvegarde
void charger() {
  prefs.begin("plateau", true);
  R.mode = prefs.getInt("mode", R.mode);          R.vitesse = prefs.getInt("vit", R.vitesse);
  R.photos = prefs.getInt("photos", R.photos);    R.tours = prefs.getInt("tours", R.tours);
  R.pauseAvant = prefs.getInt("pav", R.pauseAvant); R.pauseApres = prefs.getInt("pap", R.pauseApres);
  R.intervalle = prefs.getInt("int", R.intervalle); R.sens = prefs.getInt("sens", R.sens);
  R.pasParTour = prefs.getInt("ppt", R.pasParTour); R.periodeMin = prefs.getInt("pmin", R.periodeMin);
  R.ecranOnglet = prefs.getInt("onglet", R.ecranOnglet); R.ecranRot = prefs.getInt("rot", R.ecranRot);
  R.majAuto = prefs.getBool("maj", R.majAuto);
  R.pasEntier = prefs.getBool("entier", R.pasEntier);
  R.ssid = prefs.getString("ssid", ""); R.mdp = prefs.getString("mdp", "");
  prefs.end();
}
void sauver() {
  prefs.begin("plateau", false);
  prefs.putInt("mode", R.mode); prefs.putInt("vit", R.vitesse); prefs.putInt("photos", R.photos);
  prefs.putInt("tours", R.tours); prefs.putInt("pav", R.pauseAvant); prefs.putInt("pap", R.pauseApres);
  prefs.putInt("int", R.intervalle); prefs.putInt("sens", R.sens); prefs.putInt("ppt", R.pasParTour);
  prefs.putInt("pmin", R.periodeMin); prefs.putInt("onglet", R.ecranOnglet); prefs.putInt("rot", R.ecranRot);
  prefs.putBool("maj", R.majAuto); prefs.putBool("entier", R.pasEntier); prefs.putString("ssid", R.ssid); prefs.putString("mdp", R.mdp);
  prefs.end();
}

// ------------------------------------------------------------------ écran
Adafruit_ST7735 tft(&SPI, PIN_TFT_CS, PIN_TFT_DC, PIN_TFT_RST);
GFXcanvas16 cv(160, 128);
U8G2_FOR_ADAFRUIT_GFX u8;
#define C_FOND   0x0841
#define C_TITRE  0x2B7F
#define C_TEXTE  0xFFFF
#define C_GRIS   0x8410
#define C_VERT   0x07E8
#define C_ORANGE 0xFC60
#define C_ROUGE  0xF8A3

void ecranInit() {
  SPI.begin(PIN_TFT_SCK, -1, PIN_TFT_MOSI, PIN_TFT_CS);
  tft.initR(R.ecranOnglet == 1 ? INITR_GREENTAB : R.ecranOnglet == 2 ? INITR_REDTAB : INITR_BLACKTAB);
  tft.setRotation(R.ecranRot);
  tft.fillScreen(0);
  u8.begin(cv);
  u8.setFontMode(1);
}

void texte(int x, int y, const char* t, const uint8_t* police, uint16_t coul, bool centre = false) {
  u8.setFont(police); u8.setForegroundColor(coul);
  if (centre) x -= u8.getUTF8Width(t) / 2;
  u8.setCursor(x, y); u8.print(t);
}

void dessiner() {
  char b[48];
  cv.fillScreen(C_FOND);
  // bandeau
  cv.fillRect(0, 0, 160, 16, C_TITRE);
  texte(4, 12, NOM_MODE[R.mode], u8g2_font_helvB08_tf, C_TEXTE);
  // accu
  if (accuPct >= 0) {
    uint16_t c = accuPct > 30 ? C_VERT : accuPct > 15 ? C_ORANGE : C_ROUGE;
    cv.drawRect(134, 4, 20, 9, C_TEXTE); cv.fillRect(154, 6, 2, 5, C_TEXTE);
    cv.fillRect(136, 6, map(accuPct, 0, 100, 0, 16), 5, c);
  }
  // Bluetooth
  texte(120, 12, "B", u8g2_font_helvB08_tf, bleConnecte ? C_VERT : C_GRIS);

  // valeur principale
  if (R.mode == M_ARRET) snprintf(b, sizeof b, "%d photos", R.photos);
  else snprintf(b, sizeof b, "Vitesse %d %%", R.vitesse);
  texte(80, 40, b, u8g2_font_helvB14_tf, C_TEXTE, true);
  float sTour = periodeVitesse(R.vitesse) * (float)R.pasParTour / 1e6f;
  if (R.mode == M_ARRET) snprintf(b, sizeof b, "tous les %.1f°  -  %d tour%s", 360.0f / R.photos, max(1, R.tours), R.tours > 1 ? "s" : "");
  else if (R.mode == M_INTERVALLE) snprintf(b, sizeof b, "1 tour en %.0f s  -  photo / %d s", sTour, R.intervalle);
  else if (R.mode == M_ROULANT) snprintf(b, sizeof b, "1 tour en %.0f s  -  %d photos", sTour, R.photos);
  else snprintf(b, sizeof b, "1 tour en %.0f s", sTour);
  texte(80, 56, b, u8g2_font_helvR08_tf, C_GRIS, true);

  // progression
  if (enCours) {
    int pct = 0;
    if (photoTotal > 0) { pct = photoNum * 100 / photoTotal; snprintf(b, sizeof b, "Photo %d / %d", photoNum, photoTotal); }
    else { snprintf(b, sizeof b, "Photos : %d", photoNum); pct = (int)(angle() / 3.6f); }
    texte(80, 76, b, u8g2_font_helvB10_tf, C_VERT, true);
    cv.drawRoundRect(10, 82, 140, 10, 4, C_GRIS);
    cv.fillRoundRect(12, 84, map(pct, 0, 100, 0, 136), 6, 3, C_VERT);
  } else {
    texte(80, 80, "Touche : départ / arrêt", u8g2_font_helvR08_tf, C_TEXTE, true);
    texte(80, 92, "Appui long : mode suivant", u8g2_font_helvR08_tf, C_GRIS, true);
  }
  snprintf(b, sizeof b, "%.1f°", angle());
  texte(4, 108, b, u8g2_font_helvR08_tf, C_GRIS);
  if (message.length() && millis() - tMessage < 4000) texte(156 - u8.getUTF8Width(message.c_str()), 108, message.c_str(), u8g2_font_helvR08_tf, C_ORANGE);

  // pied : réseau
  cv.drawFastHLine(0, 114, 160, C_GRIS);
  if (WiFi.status() == WL_CONNECTED) snprintf(b, sizeof b, "%s   plateau.local", WiFi.localIP().toString().c_str());
  else snprintf(b, sizeof b, "Wi-Fi PlateauTournant  192.168.4.1");
  texte(80, 125, b, u8g2_font_5x8_tf, C_GRIS, true);
  tft.drawRGBBitmap(0, 0, cv.getBuffer(), 160, 128);
}

// ------------------------------------------------------------------ touche + potentiomètre + accu
uint32_t tAppui = 0, tDernierClic = 0;
bool appuye = false, longFait = false, clicEnAttente = false;

void lireTouche() {
  bool t = digitalRead(PIN_TOUCHE);
  uint32_t m = millis();
  if (t && !appuye) { appuye = true; tAppui = m; longFait = false; }
  if (t && appuye && !longFait && m - tAppui > 900) {          // appui long : mode suivant
    longFait = true;
    if (!enCours) { R.mode = (R.mode + 1) % NB_MODES; sauver(); }
  }
  if (!t && appuye) {
    appuye = false;
    if (!longFait) {
      if (clicEnAttente && m - tDernierClic < 400) { clicEnAttente = false; declencher(); message = "Photo test"; tMessage = m; }
      else { clicEnAttente = true; tDernierClic = m; }
    }
  }
  if (clicEnAttente && m - tDernierClic >= 400) {               // clic simple : départ / arrêt
    clicEnAttente = false;
    if (enCours) stopper(); else lancer();
  }
}

int potRef = -1;
uint32_t potModifie = 0;
void lirePot() {
  static float lisse = -1;
  int v = analogRead(PIN_POT);
  lisse = lisse < 0 ? v : lisse * 0.85f + v * 0.15f;
  int pct = constrain((int)(lisse * 100 / 4095), 0, 100);
  if (potRef < 0) { potRef = pct; return; }                     // au démarrage on ne change rien
  if (abs(pct - potRef) < 4) return;                            // il faut vraiment tourner le bouton
  potRef = pct;
  if (R.mode == M_ARRET && !enCours) R.photos = CHOIX_PHOTOS[min(NB_CHOIX - 1, pct * NB_CHOIX / 101)];
  else {
    R.vitesse = max(1, pct);
    if (enCours && enMouvement && R.mode != M_ARRET) periodeCible = periodeVitesse(R.vitesse);
  }
  potModifie = millis();
}

void lireAccu() {
  uint32_t mv = 0;
  for (int i = 0; i < 8; i++) mv += analogReadMilliVolts(PIN_ACCU);
  accuV = mv / 8.0f * 2.0f / 1000.0f;
  if (accuV < 2.5f) { accuPct = -1; return; }                    // pont non câblé
  accuPct = constrain((int)((accuV - 3.3f) * 100 / 0.9f), 0, 100);
}

// ------------------------------------------------------------------ Wi-Fi + page web + mise à jour
WebServer web(80);
bool apActif = false;

String json() {
  char b[760];
  snprintf(b, sizeof b,
    "{\"version\":\"%s\",\"mode\":%d,\"vitesse\":%d,\"photos\":%d,\"tours\":%d,\"pauseAvant\":%d,\"pauseApres\":%d,"
    "\"intervalle\":%d,\"sens\":%d,\"pasParTour\":%d,\"periodeMin\":%d,\"onglet\":%d,\"rot\":%d,\"majAuto\":%s,\"pasEntier\":%s,"
    "\"enCours\":%s,\"photoNum\":%d,\"photoTotal\":%d,\"angle\":%.1f,\"ble\":%s,\"accu\":%d,\"accuV\":%.2f,"
    "\"ssid\":\"%s\",\"ip\":\"%s\",\"sTour\":%.1f,\"message\":\"%s\"}",
    VERSION, R.mode, R.vitesse, R.photos, R.tours, R.pauseAvant, R.pauseApres, R.intervalle, R.sens, R.pasParTour,
    R.periodeMin, R.ecranOnglet, R.ecranRot, R.majAuto ? "true" : "false", R.pasEntier ? "true" : "false", enCours ? "true" : "false", photoNum, photoTotal,
    angle(), bleConnecte ? "true" : "false", accuPct, accuV, R.ssid.c_str(),
    WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString().c_str() : "192.168.4.1",
    periodeVitesse(R.vitesse) * (float)R.pasParTour / 1e6f, message.c_str());
  return String(b);
}

int argInt(const char* n, int def, int mn, int mx) { return web.hasArg(n) ? constrain(web.arg(n).toInt(), mn, mx) : def; }

String majVerifier(bool installer);

void webDemarrer() {
  web.on("/", [] { web.send_P(200, "text/html; charset=utf-8", PAGE_WEB); });
  web.on("/etat", [] { web.send(200, "application/json", json()); });
  web.on("/reglages", HTTP_POST, [] {
    R.mode = argInt("mode", R.mode, 0, NB_MODES - 1);
    R.vitesse = argInt("vitesse", R.vitesse, 1, 100);
    R.photos = argInt("photos", R.photos, 2, 360);
    R.tours = argInt("tours", R.tours, 0, 20);
    R.pauseAvant = argInt("pauseAvant", R.pauseAvant, 0, 10000);
    R.pauseApres = argInt("pauseApres", R.pauseApres, 100, 10000);
    R.intervalle = argInt("intervalle", R.intervalle, 1, 600);
    R.sens = argInt("sens", R.sens, -1, 1) >= 0 ? 1 : -1;
    R.pasParTour = argInt("pasParTour", R.pasParTour, 1000, 100000);
    R.periodeMin = argInt("periodeMin", R.periodeMin, 700, 10000);
    int ong = argInt("onglet", R.ecranOnglet, 0, 2), rot = argInt("rot", R.ecranRot, 0, 3);
    if (ong != R.ecranOnglet || rot != R.ecranRot) { R.ecranOnglet = ong; R.ecranRot = rot; ecranInit(); }
    if (web.hasArg("majAuto")) R.majAuto = web.arg("majAuto") == "1";
    if (web.hasArg("pasEntier")) R.pasEntier = web.arg("pasEntier") == "1";
    if (enCours && enMouvement && R.mode != M_ARRET) periodeCible = periodeVitesse(R.vitesse);
    sauver();
    web.send(200, "application/json", json());
  });
  web.on("/action", [] {
    String c = web.arg("c");
    if (c == "start") { if (!enCours) lancer(); }
    else if (c == "stop") stopper();
    else if (c == "photo") declencher();
    else if (c == "zero") { posDepart = pos; }
    else if (c == "gauche" || c == "droite") {            // petit déplacement manuel de 15°
      if (!enCours) { int s = R.sens; R.sens = c == "droite" ? 1 : -1; demarrerMoteur(R.pasParTour / 24, R.periodeMin); R.sens = s; }
    }
    web.send(200, "application/json", json());
  });
  web.on("/wifi", HTTP_POST, [] {
    R.ssid = web.arg("ssid"); R.mdp = web.arg("mdp"); sauver();
    web.send(200, "text/plain; charset=utf-8", "Enregistré. Le plateau redémarre et se connecte à " + R.ssid);
    delay(800); ESP.restart();
  });
  web.on("/maj", [] {
    String r = majVerifier(web.arg("installer") == "1");
    web.send(200, "text/plain; charset=utf-8", r);
  });
  web.begin();
}

void wifiDemarrer() {
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_8_5dBm);     // indispensable sur beaucoup d'ESP32-C3 SuperMini (antenne)
  if (R.ssid.length()) {
    WiFi.begin(R.ssid.c_str(), R.mdp.c_str());
    uint32_t t = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t < 12000) delay(200);
  }
  if (WiFi.status() != WL_CONNECTED) {                         // pas de Wi-Fi maison : le plateau crée le sien
    WiFi.mode(WIFI_AP_STA);
    WiFi.softAP("PlateauTournant", "plateau123");
    WiFi.setTxPower(WIFI_POWER_8_5dBm);
    apActif = true;
  }
  MDNS.begin("plateau");
  MDNS.addService("http", "tcp", 80);
}

int compareVersion(String a, String b) {
  int pa[3] = {0}, pb[3] = {0};
  sscanf(a.c_str(), "%d.%d.%d", &pa[0], &pa[1], &pa[2]);
  sscanf(b.c_str(), "%d.%d.%d", &pb[0], &pb[1], &pb[2]);
  for (int i = 0; i < 3; i++) if (pa[i] != pb[i]) return pa[i] < pb[i] ? -1 : 1;
  return 0;
}

String majVerifier(bool installer) {
  if (WiFi.status() != WL_CONNECTED) return "Pas de connexion Internet (Wi-Fi maison non relié).";
  WiFiClientSecure cli; cli.setInsecure();
  HTTPClient http;
  if (!http.begin(cli, URL_VERSION)) return "Erreur de connexion à GitHub.";
  int code = http.GET();
  if (code != 200) { http.end(); return "GitHub ne répond pas (" + String(code) + ")."; }
  String s = http.getString(); http.end();
  int i = s.indexOf("\"version\""); if (i < 0) return "Fichier version.json illisible.";
  int a = s.indexOf('"', s.indexOf(':', i) + 1), b = s.indexOf('"', a + 1);
  String v = s.substring(a + 1, b);
  if (compareVersion(VERSION, v) >= 0) return "Déjà à jour (version " VERSION ").";
  if (!installer) return "Nouvelle version disponible : " + v;
  arreterMoteur();
  message = "Mise à jour " + v; tMessage = millis(); dessiner();
  httpUpdate.rebootOnUpdate(true);
  WiFiClientSecure c2; c2.setInsecure();
  t_httpUpdate_return r = httpUpdate.update(c2, URL_BIN);
  if (r == HTTP_UPDATE_FAILED) return "Échec : " + httpUpdate.getLastErrorString();
  return "Mise à jour terminée.";
}

// ------------------------------------------------------------------ démarrage
void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) { pinMode(PIN_BOB[i], OUTPUT); digitalWrite(PIN_BOB[i], 0); }
  pinMode(PIN_TOUCHE, INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_POT, ADC_11db);
  analogSetPinAttenuation(PIN_ACCU, ADC_11db);
  charger();
  esp_timer_create_args_t args = {};
  args.callback = tic; args.name = "pas";
  esp_timer_create(&args, &minuterie);

  ecranInit();
  cv.fillScreen(C_FOND);
  texte(80, 55, "Plateau tournant", u8g2_font_helvB12_tf, C_TEXTE, true);
  texte(80, 75, "version " VERSION, u8g2_font_helvR08_tf, C_GRIS, true);
  texte(80, 95, "Connexion Wi-Fi...", u8g2_font_helvR08_tf, C_GRIS, true);
  tft.drawRGBBitmap(0, 0, cv.getBuffer(), 160, 128);

  wifiDemarrer();
  webDemarrer();
  bleDemarrer();
  lireAccu();
  if (R.majAuto && WiFi.status() == WL_CONNECTED) {
    String r = majVerifier(true);                              // redémarre tout seul si une version plus récente existe
    message = r.startsWith("Déjà") ? "" : r; tMessage = millis();
  }
}

void loop() {
  web.handleClient();
  lireTouche();
  suivreSequence();
  static uint32_t tPot = 0, tEcran = 0, tAccu = 0, tWifi = 0;
  uint32_t m = millis();
  if (m - tPot > 40) { tPot = m; lirePot(); }
  if (potModifie && m - potModifie > 2000) { potModifie = 0; sauver(); }   // réglage au bouton mémorisé
  if (m - tEcran > 150) { tEcran = m; dessiner(); }
  if (m - tAccu > 10000) { tAccu = m; lireAccu(); if (hid && accuPct >= 0) hid->setBatteryLevel(accuPct); }
  // Wi-Fi maison revenu : on coupe le point d'accès
  if (apActif && R.ssid.length() && m - tWifi > 30000) {
    tWifi = m;
    if (WiFi.status() == WL_CONNECTED) { WiFi.softAPdisconnect(true); WiFi.mode(WIFI_STA); apActif = false; }
    else if (!enCours && WiFi.softAPgetStationNum() == 0) WiFi.begin(R.ssid.c_str(), R.mdp.c_str());
  }
  delay(2);
}

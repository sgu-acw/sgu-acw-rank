/*
 * Workshop heartbeat — ESP8266.
 *
 * POSTs /heartbeat over 2.4 GHz Wi-Fi. The server timestamps each report.
 * The device clock is only needed to validate public HTTPS certificates.
 *
 * Build: see README.md (arduino-cli, esp8266 core).
 */

#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>
#include <WiFiClientSecure.h>
#include <time.h>

#include "secrets.h"

#ifdef OTA_PASSWORD
#include <ArduinoOTA.h>
#ifndef OTA_SIGNING_PUBLIC_KEY
#error OTA_PASSWORD requires OTA_SIGNING_PUBLIC_KEY
#endif
static_assert(sizeof(OTA_PASSWORD) >= 17, "Use a random OTA password of at least 16 characters");
#endif

#ifndef USE_TLS
#define USE_TLS 0
#endif
#ifndef USE_PUBLIC_CA
#define USE_PUBLIC_CA 0
#endif
#ifndef HEARTBEAT_FALLBACK_IP
#define HEARTBEAT_FALLBACK_IP ""
#endif
#if USE_TLS && USE_PUBLIC_CA
#include "heartbeat-ca.h"
#endif
#ifndef BEAT_INTERVAL_SECONDS
#define BEAT_INTERVAL_SECONDS 30
#endif
#ifndef DEEP_SLEEP_SECONDS
#define DEEP_SLEEP_SECONDS 0
#endif
#ifndef WIFI_TIMEOUT_MS
#define WIFI_TIMEOUT_MS 20000
#endif
#ifndef HTTP_TIMEOUT_MS
#define HTTP_TIMEOUT_MS 8000
#endif
#ifndef BEAT_RETRY_MS
#define BEAT_RETRY_MS 5000
#endif
#ifndef RECOVERY_RESTART_MS
#define RECOVERY_RESTART_MS (15UL * 60 * 1000)
#endif
#ifndef FIRMWARE_VERSION
#define FIRMWARE_VERSION "2026.11.26-ota.5"
#endif
#ifndef LED_ACTIVE_LOW
#define LED_ACTIVE_LOW 1
#endif
#ifndef LED_PIN
#define LED_PIN LED_BUILTIN
#endif

#if defined(OTA_PASSWORD) && DEEP_SLEEP_SECONDS > 0
#error OTA requires an always-awake device
#endif

#if USE_TLS && !USE_PUBLIC_CA
// Pinned public key of the origin certificate (RSA-2048, valid to 2041-09-24).
//
// Pinning rather than chain validation, deliberately: the origin serves a bare
// leaf carrying CA:FALSE, so there is no CA for BearSSL to anchor on. Pinning
// also means no NTP is needed, because there is no validity window to check.
// Re-provision with:
//   echo | openssl s_client -connect 154.9.228.109:443 \
//            -servername hb.hsn8086.com 2>/dev/null \
//     | openssl x509 -pubkey -noout
static const char ORIGIN_PUBKEY[] =
    "-----BEGIN PUBLIC KEY-----\n"
    "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAq4BrEBhiZl0D6tCUi3F9\n"
    "FSumyEK9hWrtiL75ykrhu0550buMYu9y5Yx6dOp4yw197yyNztnd7d2n6caQqLBa\n"
    "6Zehlw+ZTfYV6jSErBSis9xmVMP59uX2uFeOAL+bFUR+505yY5CHAp4fIoOXZ779\n"
    "5vxt59p6YxOw/KmJPDd8Em4mlkTLyvzCyiCbONiO4sNWQHj9XieCtoSTJOVHWVde\n"
    "V3zNFvrjVw90kpKJXebLYQbAdx9ttmmgSFL9gKgYtM85pM+AkvjP7Ad8B1uKIVJs\n"
    "zfYnr+QxYEJSSqunQ8GOMUnR2VTFLizFR5cVzwtBNPHUIaFkxgfGiixXER6yIXEV\n"
    "9wIDAQAB\n"
    "-----END PUBLIC KEY-----\n";
#endif

static uint32_t wifiAttemptAt;
static uint32_t nextBeatAt;
static uint32_t recoverySince;
static bool wifiWasConnected;
static bool loggedConnectFailure;
#if USE_TLS && USE_PUBLIC_CA
static bool waitingForClock;
static constexpr time_t EARLIEST_VALID_TIME = 1767225600; // 2026-01-01 UTC

// HTTPClient clones its transport before connecting. Give each request a new
// TLS context, but use the same trust anchors and preserve the name for SNI.
class HeartbeatTlsClient : public BearSSL::WiFiClientSecureCtx {
public:
  HeartbeatTlsClient() {
    static BearSSL::X509List roots(HEARTBEAT_CA_PEM);
    setTrustAnchors(&roots);
  }

  std::unique_ptr<WiFiClient> clone() const override {
    return std::unique_ptr<WiFiClient>(new HeartbeatTlsClient);
  }

  int connect(const char* host, uint16_t port) override {
    IPAddress resolved, fallback;
    const bool hasFallback = fallback.fromString(HEARTBEAT_FALLBACK_IP);
    const bool resolvedOk = WiFi.hostByName(host, resolved, 2500);
    if (resolvedOk && connectTo(resolved, host, port)) return 1;
    if (hasFallback && (!resolvedOk || resolved != fallback) &&
        connectTo(fallback, host, port)) {
      Serial.printf("[net] connected to %s via fallback %s\n", host, HEARTBEAT_FALLBACK_IP);
      return 1;
    }
    return 0;
  }

private:
  bool connectTo(const IPAddress& address, const char* host, uint16_t port) {
    setTimeout(2500);
    if (!WiFiClient::connect(address, port)) return false;
    setTimeout(HTTP_TIMEOUT_MS);
    if (_connectSSL(host)) return true;
    char reason[128];
    if (getLastSSLError(reason, sizeof(reason)) != 0) {
      Serial.printf("[tls] %s: %s\n", address.toString().c_str(), reason);
    }
    stop();
    return false;
  }
};
#endif

#ifdef OTA_PASSWORD
static bool otaListening;
static BearSSL::PublicKey otaKey(OTA_SIGNING_PUBLIC_KEY);
static BearSSL::HashSHA256 otaHash;
static BearSSL::SigningVerifier otaVerifier(&otaKey);
#endif

static void led(bool on) {
#if LED_ACTIVE_LOW
  digitalWrite(LED_PIN, on ? LOW : HIGH);
#else
  digitalWrite(LED_PIN, on ? HIGH : LOW);
#endif
}

static void blink(int times, int holdMs) {
  for (int i = 0; i < times; i++) {
    led(true);
    delay(holdMs);
    led(false);
    delay(holdMs);
  }
}

static void connectWifi() {
  wifiAttemptAt = millis();
  Serial.printf("[wifi] joining %s (previous status=%d)\n", WIFI_SSID, (int)WiFi.status());
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

static void logConnectFailure() {
  IPAddress address;
  if (!WiFi.hostByName(HEARTBEAT_HOST, address, 2500)) {
    Serial.printf("[net] DNS lookup failed for %s\n", HEARTBEAT_HOST);
    return;
  }
  WiFiClient probe;
  probe.setTimeout(2500);
  const bool tcp = probe.connect(address, HEARTBEAT_PORT);
  probe.stop();
  Serial.printf("[net] %s resolved to %s; TCP port %u %s\n", HEARTBEAT_HOST,
                address.toString().c_str(), static_cast<unsigned>(HEARTBEAT_PORT),
                tcp ? "reachable" : "unreachable");
}

static int beat() {
#if USE_TLS
#if USE_PUBLIC_CA
  HeartbeatTlsClient client;
#else
  BearSSL::WiFiClientSecure client;
  static BearSSL::PublicKey pinned(ORIGIN_PUBKEY);
  client.setKnownKey(&pinned);
#endif
#else
  WiFiClient client;
#endif
  client.setTimeout(HTTP_TIMEOUT_MS);

  HTTPClient http;
  http.setTimeout(HTTP_TIMEOUT_MS);
  http.setReuse(false);

  if (!http.begin(client, HEARTBEAT_HOST, HEARTBEAT_PORT, HEARTBEAT_PATH, USE_TLS != 0)) {
    Serial.println(F("[beat] begin failed"));
    return -1;
  }
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  http.addHeader("X-Firmware-Version", FIRMWARE_VERSION);
  http.addHeader("Content-Type", "text/plain");
  int status = http.POST(String());
#if USE_TLS && !USE_PUBLIC_CA
  if (status == HTTPC_ERROR_CONNECTION_FAILED) {
    char reason[128];
    if (client.getLastSSLError(reason, sizeof(reason)) != 0) {
      Serial.printf("[tls] %s\n", reason);
    }
  }
#endif
  http.end();

  if (status < 0) {
    Serial.printf("[beat] transport error %d: %s\n", status, HTTPClient::errorToString(status).c_str());
  } else {
    Serial.printf("[beat] HTTP %d\n", status);
  }
  return status;
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  led(false);
  Serial.begin(115200);
  delay(200);
  Serial.println();
  Serial.printf("workshop-heartbeat / esp8266 %s (reset: %s)\n",
                FIRMWARE_VERSION, ESP.getResetReason().c_str());

  Serial.print(F("[cfg] target "));
  Serial.print(USE_TLS ? F("https://") : F("http://"));
  Serial.print(HEARTBEAT_HOST);
  Serial.print(':');
  Serial.print(HEARTBEAT_PORT);
  Serial.println(HEARTBEAT_PATH);

#if DEEP_SLEEP_SECONDS > 0
  Serial.print(F("[cfg] deep sleep "));
  Serial.print(DEEP_SLEEP_SECONDS);
  Serial.println(F("s between beats"));
#else
  Serial.print(F("[cfg] beat every "));
  Serial.print(BEAT_INTERVAL_SECONDS);
  Serial.println(F("s"));
#endif

#ifdef OTA_PASSWORD
  if (!otaKey.isRSA()) {
    Serial.println(F("[ota] disabled: invalid RSA signing key"));
  } else {
    Update.installSignature(&otaHash, &otaVerifier);
    ArduinoOTA.setPort(8266);
    ArduinoOTA.setHostname("workshop-heartbeat");
    ArduinoOTA.setPassword(OTA_PASSWORD);
    ArduinoOTA.onStart([]() { Serial.println(F("[ota] receiving update")); });
    ArduinoOTA.onEnd([]() {
      Serial.println(F("[ota] signature accepted, rebooting"));
      Serial.flush();
    });
    ArduinoOTA.onError([](ota_error_t error) {
      Serial.printf("[ota] failed: %u\n", static_cast<unsigned int>(error));
    });
  }
#endif

  recoverySince = millis();
  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.hostname("workshop-heartbeat");
  connectWifi();
}

void loop() {
  const uint32_t now = millis();
  const bool connected = WiFi.status() == WL_CONNECTED;
  if (connected != wifiWasConnected) {
    wifiWasConnected = connected;
    if (connected) {
      Serial.printf("[wifi] IP %s, gateway %s, DNS %s, RSSI %d dBm\n",
                    WiFi.localIP().toString().c_str(), WiFi.gatewayIP().toString().c_str(),
                    WiFi.dnsIP().toString().c_str(), WiFi.RSSI());
      nextBeatAt = now;
      loggedConnectFailure = false;
#if USE_TLS && USE_PUBLIC_CA
      configTime(0, 0, "ntp.aliyun.com", "time.cloudflare.com", "cn.pool.ntp.org");
#endif
#ifdef OTA_PASSWORD
      if (otaKey.isRSA()) {
        ArduinoOTA.begin(false);
        otaListening = true;
        Serial.println(F("[ota] listening on UDP 8266"));
      }
#endif
    } else {
      Serial.printf("[wifi] disconnected, status=%d\n", (int)WiFi.status());
      wifiAttemptAt = now;
#ifdef OTA_PASSWORD
      if (otaListening) ArduinoOTA.end();
      otaListening = false;
#endif
    }
  }

#ifdef OTA_PASSWORD
  if (otaListening) ArduinoOTA.handle();
#endif

  bool readyToSend = connected;
#if USE_TLS && USE_PUBLIC_CA
  if (connected) {
    readyToSend = time(nullptr) >= EARLIEST_VALID_TIME;
    if (!readyToSend && !waitingForClock) Serial.println(F("[tls] waiting for NTP"));
    if (readyToSend && waitingForClock) Serial.println(F("[tls] clock synchronized"));
    waitingForClock = !readyToSend;
  }
#endif
  if (readyToSend && static_cast<int32_t>(now - nextBeatAt) >= 0) {
    const int status = beat();
    if (status == HTTPC_ERROR_CONNECTION_FAILED && !loggedConnectFailure) {
      loggedConnectFailure = true;
      logConnectFailure();
    } else if (status > 0) {
      loggedConnectFailure = false;
    }
    const bool ok = status >= 200 && status < 300;
    const bool rejected = status == 401 || status == 403;
    if (ok || rejected) recoverySince = millis();
    if (rejected) Serial.println(F("[beat] credentials rejected; check device token"));
    const uint32_t interval = ok || status > 0 ? BEAT_INTERVAL_SECONDS * 1000UL : BEAT_RETRY_MS;
    nextBeatAt = millis() + interval;
    blink(ok ? 1 : 4, ok ? 150 : 60);
  }

#if DEEP_SLEEP_SECONDS > 0
  if (connected || now - wifiAttemptAt >= WIFI_TIMEOUT_MS) {
    Serial.println(F("[sys] sleeping"));
    Serial.flush();
    ESP.deepSleep(static_cast<uint64_t>(DEEP_SLEEP_SECONDS) * 1000000ULL);
  }
#else
  if (!connected && now - wifiAttemptAt >= WIFI_TIMEOUT_MS) connectWifi();
  if (millis() - recoverySince >= RECOVERY_RESTART_MS) {
    Serial.println(F("[sys] heartbeat recovery restart"));
    Serial.flush();
    ESP.restart();
  }
#endif
  delay(5);
}

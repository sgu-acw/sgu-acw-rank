// Copy to secrets.h (which is gitignored) and fill in.
#pragma once

// 2.4GHz only on ESP8266. Set the SSID broadcast on that band.
#define WIFI_SSID "workshop-2g"
#define WIFI_PASSWORD "changeme"

// Cloudflare-proxied ingest endpoint.
#define HEARTBEAT_HOST "hb.hsn8086.com"
#define HEARTBEAT_PORT 443
#define HEARTBEAT_PATH "/heartbeat"

// From `bash add-device.sh esp8266` on the origin host.
#define DEVICE_TOKEN "paste-token-here"

// ---- optional overrides ----

// Validate the edge certificate against the bundled public roots.
#define USE_TLS 1
#define USE_PUBLIC_CA 1
// Optional IPv4 fallback when the network cannot route to the DNS answer.
// #define HEARTBEAT_FALLBACK_IP "192.0.2.1"

// Seconds between beats. Must stay comfortably under the server TTL (90s).
#define BEAT_INTERVAL_SECONDS 30

// >0 = deep sleep between beats (needs GPIO16 wired to RST on most boards).
#define DEEP_SLEEP_SECONDS 0

// 1 for the usual active-low LED on ESP-12 modules, 0 otherwise.
#define LED_ACTIVE_LOW 1

// Set both values to enable LAN OTA. Keep the private key off the device.
// #define OTA_PASSWORD "replace-with-a-random-password"
// #define OTA_SIGNING_PUBLIC_KEY "-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----\n"

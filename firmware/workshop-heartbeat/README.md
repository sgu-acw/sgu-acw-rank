# ESP8266 heartbeat

An ESP8266 replaces the Pi's SSH heartbeat with an HTTP POST. Everything on
the server side is shared with the Pi path — same API, same 90s TTL rule, same
`/status` shape. The token identifies the device, so the firmware never sends
an id.

Compiled and flashed on a D1 mini-style ESP8266EX / 4MB board on 2026-11-02,
using Arduino CLI 1.5.2-rc.1 and ESP8266 core 3.1.2. Flash write verification
passed at 115200 baud. On a 2.4GHz test network, the board sent consecutive
HTTP 200 heartbeats about 30 seconds apart and resumed reporting after a
reset. The server's `esp8266` timestamps advanced, and the public status page
showed the device online. The workshop Wi-Fi was not in range during testing;
that network still needs on-site verification.

After testing, the device was switched back to the workshop Wi-Fi profile
and the firmware was flashed and verified again. On site, USB power is
enough for it to retry Wi-Fi association and resume heartbeats automatically.

## Wiring the server side first

```bash
# on the origin host, after install-origin.sh
bash add-device.sh esp8266
```

That prints the token. Put it in `secrets.h`. Rotating is the same command;
revoking is `bash add-device.sh --remove esp8266`.

The device posts to `https://hb.hsn8086.com/heartbeat` through Cloudflare.
Use `cf dns records list --zone hsn8086.com --name hb.hsn8086.com` to check
that the record is proxied.

## Build

```bash
arduino-cli config init
arduino-cli config add board_manager.additional_urls \
  https://arduino.esp8266.com/stable/package_esp8266com_index.json
arduino-cli core update-index
arduino-cli core install esp8266:esp8266

cp secrets.example.h secrets.h      # then fill it in

arduino-cli compile --fqbn esp8266:esp8266:d1_mini .
arduino-cli upload  --fqbn esp8266:esp8266:d1_mini -p /dev/ttyUSB0 .
```

Swap `d1_mini` for `nodemcuv2` or whatever matches the board.

A connection check that leaves the device's last-seen timestamp untouched:

```bash
curl -i -X POST https://hb.hsn8086.com/heartbeat
# HTTP 401 with {"error": "missing token"}
```

## LAN firmware updates

For the workshop's 4 MB D1 mini, build with `--fqbn
esp8266:esp8266:d1_mini:eesz=4M` (no filesystem). In the local `secrets.h`, set
`OTA_PASSWORD` to a random password of at least 16 characters and
`OTA_SIGNING_PUBLIC_KEY` to the matching RSA public PEM (with `\n` line
breaks). Keep `DEEP_SLEEP_SECONDS` at `0`. The RSA signing key is separate
from the heartbeat endpoint's TLS key; keep the private key outside the sketch
and source control. Treat the compiled firmware as private as it also contains
the Wi-Fi and device credentials.

Flash the first OTA-capable image by USB. Subsequent updates use the Arduino
ESP8266 core's signing and upload tools from a machine that can reach the
device's LAN IP:

```bash
python3 "$ESP8266_CORE/tools/signing.py" --mode sign \
  --privatekey "$OTA_PRIVATE_KEY" --bin "$FIRMWARE_BIN" \
  --out "$FIRMWARE_BIN.signed"
python3 "$ESP8266_CORE/tools/espota.py" -i "$DEVICE_IP" -p 8266 \
  -a "$OTA_PASSWORD" -f "$FIRMWARE_BIN.signed"
```

Use the IP printed in the serial log or shown in the router's client list.
Keep the upload port on the LAN. The new version should appear in the startup
log and the server's `esp8266` heartbeat timestamp should resume advancing.
The bootloader does not have A/B rollback: a failed transfer or bad signature
leaves the old firmware in place, but a firmware that fails after being applied
may require USB recovery. Keep a known-good image with the same configuration.

## Two things that will bite

**2.4GHz only.** The ESP8266 has no 5GHz radio. Use the actual SSID broadcast
on 2.4GHz; a dual-band router may use a different name for each band.
A captive portal will also strand it.

**Deep sleep needs a wire.** `DEEP_SLEEP_SECONDS > 0` requires GPIO16 wired to
RST on most boards, otherwise the chip sleeps forever. Mains-powered is
simpler: leave `DEEP_SLEEP_SECONDS` at 0 and let it loop.

## Transport

The example configuration enables HTTPS and public CA validation. The
firmware synchronizes its clock with NTP, then validates the server name and
certificate chain against the Google Trust Services roots in `heartbeat-ca.h`.
Update those roots if the Cloudflare certificate moves to a different CA.

`HEARTBEAT_FALLBACK_IP` can supply an alternate IPv4 address. The device tries
the DNS answer first and keeps the same hostname for TLS verification and HTTP
if it connects to the fallback. Check the fallback against current DNS answers
before configuring it, since Cloudflare addresses can change.

A deployment that connects straight to the origin can set `USE_PUBLIC_CA 0`
with `USE_TLS 1` to use the origin public key in the sketch.

## Reading the LED

One slow blink for a successful heartbeat; four fast blinks for a failed request.
`LED_ACTIVE_LOW 1` suits the usual active-low LED on ESP-12 modules.

## Troubleshooting

If USB serial appears but esptool receives no data, check the 3V3 and RST
voltages. On the board tested above, a crushed reset switch shorted RST to
ground (0.5 ohms). Removing the damaged switch restored RST to 3.305V and
serial communication. The original 4MB AT firmware was backed up before
writing this sketch. High-speed reads failed on this setup; 115200 baud
worked for both the full backup and flashing.

The serial log separates Wi-Fi connection status, HTTP transport errors, and
server responses. A Wi-Fi `status=1` means no matching network was found;
check the SSID, 2.4GHz availability, and coverage. An HTTP `401` or `403`
points to device credentials. For other prolonged failures, the board keeps
retrying and restarts after 15 minutes without a successful heartbeat.

For a connection failure (`-1`), the serial log shows whether DNS resolved
the heartbeat host and whether a TCP connection to its port succeeded.
On 2026-11-26, the workshop board joined Wi-Fi and resolved the host, but
could not reach the heartbeat server on either port 80 or 443. The same board
could reach the router and received HTTP 204 from a public connectivity
check. Firmware `2026.11.26-ota.3` was flashed by USB with pinned-key HTTPS on
443. A signed OTA upload from a Mac on the workshop LAN returned `OK`, and
the serial log confirmed signature acceptance and normal startup afterward.

The Mac also timed out against the direct heartbeat host on ports 80 and 443
with curl's application proxy disabled and the Wi-Fi interface selected.
With the Mac's local proxy, the public site's `/heartbeat` returned the
expected `401` for a request without a token, while the direct heartbeat host
still timed out. The public site's response does not establish a working
route from the ESP8266, and its heartbeat timestamp did not advance.

Later that day, `cf` enabled proxying for `hb.hsn8086.com`. The ESP8266
could open TCP port 443 on `104.21.15.19` but timed out on
`172.67.161.7`, the other DNS answer. Firmware `2026.11.26-ota.5` enables
public CA validation and configures the reachable address as a fallback.
The board returned two consecutive HTTP 200 responses on the workshop
network, and the server recorded them at 17:54:24 and 17:55:02 UTC+8.
Neither successful report logged a fallback connection.

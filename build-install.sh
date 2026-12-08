#!/bin/sh
# Build, install and launch the debug app on the attached Xiaomi.
#
# Install method, deliberate: push to /data/local/tmp then `pm install` on the device,
# rather than `adb install`. HyperOS blocks adb's streamed install intermittently with
# INSTALL_FAILED_USER_RESTRICTED; the device-side `pm install` path is permitted.
set -e
ADB=/opt/homebrew/bin/adb

# ANDROID_SERIAL if set, else the wireless (ip:port) device, else the only attached one.
resolve_device() {
  if [ -n "${ANDROID_SERIAL:-}" ]; then echo "$ANDROID_SERIAL"; return; fi
  w=$("$ADB" devices | awk 'NR>1 && $2=="device" && $1 ~ /:[0-9]+$/ {print $1}')
  if [ "$(echo "$w" | grep -c .)" = "1" ]; then echo "$w"; return; fi
  n=$("$ADB" devices | awk 'NR>1 && $2=="device"' | wc -l | tr -d ' ')
  if [ "$n" = "1" ]; then "$ADB" devices | awk 'NR>1 && $2=="device" {print $1}'; return; fi
  echo ""
}
DEVICE=$(resolve_device)
if [ -z "$DEVICE" ]; then
  echo "need exactly one attached device, or set ANDROID_SERIAL. Attached:" >&2
  "$ADB" devices | awk 'NR>1 && NF' >&2
  exit 1
fi
PKG=lamginx.reartama.dev
STAGE=/data/local/tmp/rear-tamagotchi.apk

: "${JAVA_HOME:=/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
export JAVA_HOME

./gradlew :app:assembleDebug
"$ADB" -s "$DEVICE" push app/build/outputs/apk/debug/app-debug.apk "$STAGE" >/dev/null
"$ADB" -s "$DEVICE" shell pm install -r "$STAGE"
"$ADB" -s "$DEVICE" shell rm -f "$STAGE"

# `pm install -r` kills the app, so launch it again; go HOME afterwards unless LAUNCH=1.
"$ADB" -s "$DEVICE" shell am start -n "$PKG/lamginx.reartama.ui.MainActivity" >/dev/null
if [ "${LAUNCH:-0}" = "1" ]; then
  echo "installed and left open on $DEVICE"
else
  sleep 1
  "$ADB" -s "$DEVICE" shell input keyevent KEYCODE_HOME >/dev/null
  echo "installed on $DEVICE (front UI dismissed)"
fi

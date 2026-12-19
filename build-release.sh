#!/bin/sh
# Build the release APK, signed with the app's one release key, and check that it is that key.
#
# Every APK that is shared must carry the same key: Android refuses an update signed by another,
# and Play Protect's trust in the app builds up per key. release-cert.sha256 pins the key's
# fingerprint, so a build signed by any other key fails here instead of being shared.
#
# The keystore and its password stay outside the repository (README, "Release signing"):
#   ~/.reartama-signing/env           read first if present; sets any of the variables below
#   KEYSTORE_PATH                     default ~/.reartama-signing/release.jks
#   KEY_ALIAS                         default reartama
#   KEYSTORE_PASSWORD, KEY_PASSWORD   default the macOS Keychain item "reartama-release"
set -e
cd "$(dirname "$0")"

SIGNING_DIR="$HOME/.reartama-signing"
if [ -f "$SIGNING_DIR/env" ]; then
  # Values already in the environment win over the file.
  _path=${KEYSTORE_PATH:-}; _alias=${KEY_ALIAS:-}; _sp=${KEYSTORE_PASSWORD:-}; _kp=${KEY_PASSWORD:-}
  . "$SIGNING_DIR/env"
  KEYSTORE_PATH=${_path:-${KEYSTORE_PATH:-}}; KEY_ALIAS=${_alias:-${KEY_ALIAS:-}}
  KEYSTORE_PASSWORD=${_sp:-${KEYSTORE_PASSWORD:-}}; KEY_PASSWORD=${_kp:-${KEY_PASSWORD:-}}
  unset _path _alias _sp _kp
fi
: "${KEYSTORE_PATH:=$SIGNING_DIR/release.jks}"
: "${KEY_ALIAS:=reartama}"
if [ ! -f "$KEYSTORE_PATH" ]; then
  echo "no keystore at $KEYSTORE_PATH; see README, \"Release signing\"" >&2
  exit 1
fi
# Gradle resolves a relative path from app/, so hand it an absolute one.
KEYSTORE_PATH="$(cd "$(dirname "$KEYSTORE_PATH")" && pwd)/$(basename "$KEYSTORE_PATH")"
if [ -z "${KEYSTORE_PASSWORD:-}" ]; then
  KEYSTORE_PASSWORD=$(security find-generic-password -s reartama-release -a "$USER" -w 2>/dev/null) || {
    echo "no keystore password: set KEYSTORE_PASSWORD or add the Keychain item (README, \"Release signing\")" >&2
    exit 1
  }
fi
: "${KEY_PASSWORD:=$KEYSTORE_PASSWORD}"
export KEYSTORE_PATH KEY_ALIAS KEYSTORE_PASSWORD KEY_PASSWORD

# Android refuses an update whose versionCode is lower than the installed one's; the commit
# count only grows on main.
: "${VERSION_CODE:=$(git rev-list --count HEAD)}"
export VERSION_CODE
if [ -z "${CI_COMMIT_TAG:-}" ]; then
  CI_COMMIT_TAG=$(git describe --tags --exact-match 2>/dev/null || true)
fi
if [ -n "$CI_COMMIT_TAG" ]; then export CI_COMMIT_TAG; else unset CI_COMMIT_TAG; fi
if [ -n "$(git status --porcelain)" ]; then
  echo "warning: uncommitted changes; this APK will not match any commit" >&2
fi

if [ -z "${JAVA_HOME:-}" ]; then
  for j in "/Applications/Android Studio.app/Contents/jbr/Contents/Home" /opt/homebrew/opt/openjdk@17; do
    if [ -x "$j/bin/java" ]; then JAVA_HOME=$j; break; fi
  done
fi
export JAVA_HOME
PATH="$JAVA_HOME/bin:$PATH"

./gradlew :app:assembleRelease

SDK=${ANDROID_HOME:-$(sed -n 's/^sdk\.dir=//p' local.properties 2>/dev/null)}
APKSIGNER=$(ls "$SDK"/build-tools/*/apksigner 2>/dev/null | tail -1)
if [ -z "$APKSIGNER" ]; then
  echo "apksigner not found under $SDK/build-tools; set ANDROID_HOME" >&2
  exit 1
fi

APK=app/build/outputs/apk/release/app-release.apk
CERTS=$("$APKSIGNER" verify --print-certs "$APK")
if [ "$(echo "$CERTS" | grep -c 'certificate SHA-256 digest')" != "1" ]; then
  echo "expected exactly one signer on $APK" >&2
  exit 1
fi
FP=$(echo "$CERTS" | sed -n 's/^Signer #1 certificate SHA-256 digest: //p')

PIN=release-cert.sha256
if [ -f "$PIN" ]; then
  if [ "$FP" != "$(tr -d ' \n' < "$PIN")" ]; then
    echo "SIGNED WITH THE WRONG KEY: $FP" >&2
    echo "expected $(cat "$PIN") (from $PIN); the APK was deleted" >&2
    rm -f "$APK"
    exit 1
  fi
else
  echo "$FP" > "$PIN"
  echo "first release: pinned this key's fingerprint in $PIN; commit that file"
fi

echo "signed release: $APK"
NAME=${CI_COMMIT_TAG:-v0.1.0-dev}
echo "  version code $VERSION_CODE, name ${NAME#v}"
echo "  key SHA-256  $FP"

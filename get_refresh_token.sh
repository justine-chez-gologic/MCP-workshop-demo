#!/usr/bin/env bash
set -e

# ============================================================
# Spotify Refresh Token Generator (macOS compatible)
# ============================================================

ENV_FILE=".env"
REDIRECT_URI="http://127.0.0.1:8888/callback"
PORT=8888

# --- Load .env ---------------------------------------------------------
if [[ ! -f "$ENV_FILE" ]]; then
  echo "❌ No .env file found in $(pwd)"
  exit 1
fi

export $(grep -v '^#' "$ENV_FILE" | xargs)

if [[ -z "$SPOTIFY_CLIENT_ID" || -z "$SPOTIFY_CLIENT_SECRET" ]]; then
  echo "❌ Missing SPOTIFY_CLIENT_ID or SPOTIFY_CLIENT_SECRET in .env"
  exit 1
fi

# --- Build authorization URL ------------------------------------------
AUTH_URL="https://accounts.spotify.com/authorize?client_id=${SPOTIFY_CLIENT_ID}&response_type=code&redirect_uri=${REDIRECT_URI}&scope=user-modify-playback-state%20user-read-playback-state%20user-read-currently-playing%20user-read-private%20user-read-email"

echo "🎧 Opening Spotify login in your browser..."
echo "If it doesn't open automatically, visit this URL:"
echo "$AUTH_URL"
echo

if command -v open &>/dev/null; then
  open "$AUTH_URL"
elif command -v xdg-open &>/dev/null; then
  xdg-open "$AUTH_URL"
else
  echo "⚠️ Couldn't auto-open browser, please open it manually."
fi

# --- Listen for redirect -----------------------------------------------
echo "🚀 Waiting for Spotify redirect on port $PORT..."

CODE=$(nc -l $PORT | grep "GET /callback" | sed -E 's/^GET \/callback\?code=([^& ]+).*/\1/')

# Send browser response
echo -e "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n✅ You can close this window now!" | nc 127.0.0.1 $PORT || true

if [[ -z "$CODE" ]]; then
  echo "❌ Failed to capture authorization code."
  exit 1
fi

echo "✅ Authorization code captured."

# --- Exchange code for tokens -----------------------------------------
echo "🔁 Exchanging code for access & refresh tokens..."

RESPONSE=$(curl -s -X POST "https://accounts.spotify.com/api/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -u "${SPOTIFY_CLIENT_ID}:${SPOTIFY_CLIENT_SECRET}" \
  -d "grant_type=authorization_code&code=${CODE}&redirect_uri=${REDIRECT_URI}")

ACCESS_TOKEN=$(echo "$RESPONSE" | grep -o '"access_token":"[^"]*"' | cut -d':' -f2 | tr -d '"')
REFRESH_TOKEN=$(echo "$RESPONSE" | grep -o '"refresh_token":"[^"]*"' | cut -d':' -f2 | tr -d '"')

if [[ -z "$REFRESH_TOKEN" ]]; then
  echo "❌ Failed to get refresh token. Full response:"
  echo "$RESPONSE"
  exit 1
fi

echo "✅ Refresh token received!"

# --- Write refresh token to .env ---------------------------------------
if grep -q "^SPOTIFY_REFRESH_TOKEN=" "$ENV_FILE"; then
  sed -i.bak "s|^SPOTIFY_REFRESH_TOKEN=.*|SPOTIFY_REFRESH_TOKEN=${REFRESH_TOKEN}|" "$ENV_FILE"
else
  echo "SPOTIFY_REFRESH_TOKEN=${REFRESH_TOKEN}" >> "$ENV_FILE"
fi

echo
echo "💾 Updated .env with your refresh token."
echo "🎟️ Access token (temporary): $ACCESS_TOKEN"
echo "🔁 Refresh token: $REFRESH_TOKEN"
echo
echo "✅ Done! You can now start your Spotify MCP server."

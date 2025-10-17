import os
import requests
from typing import Optional, Dict, Any, List
from fastmcp import FastMCP, Context
from fastmcp.utilities.types import Image
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create the FastMCP server instance
mcp = FastMCP(
    name="Spotify MCP Server",
    instructions="A comprehensive Spotify integration server that allows you to control music playback, search for tracks, get current playing info, and manage your Spotify experience. Includes tools for playing music, searching, and getting playback status."
)

# =============================================================================
# TOKEN HANDLING
# =============================================================================

def get_spotify_token() -> str:
    """Get a fresh Spotify access token using the refresh token."""
    refresh_token = os.getenv("SPOTIFY_REFRESH_TOKEN")
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    
    if not all([refresh_token, client_id, client_secret]):
        raise ValueError("Missing Spotify credentials in environment variables")
    
    response = requests.post(
        "https://accounts.spotify.com/api/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token
        },
        auth=(client_id, client_secret),
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    if response.status_code != 200:
        raise Exception(f"Failed to get Spotify token: {response.text}")
    
    token_data = response.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise Exception("Spotify did not return an access token.")
    
    return access_token

def make_spotify_request(endpoint: str, method: str = "GET", data: dict = None, params: dict = None) -> dict:
    """Make an authenticated request to the Spotify API."""
    token = get_spotify_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    url = f"https://api.spotify.com/v1{endpoint}"
    response = requests.request(method, url, headers=headers, json=data, params=params)
    
    if response.status_code == 204:  # No content (success for some Spotify endpoints)
        return {}
    
    if response.status_code not in [200, 201]:
        raise Exception(f"Spotify API error ({response.status_code}): {response.text}")
    
    return response.json() if response.text else {}


@mcp.tool()
def play_song(track_uri: str = "spotify:track:4uLU6hMCjMI75M1A2tKUQC",
              device_id: Optional[str] = "7d5781180be6467a15fd8edbb001881b913ae229",
              ctx: Optional[Context] = None) -> str:
    """Play a specific song on Spotify.
    
    Args:
        track_uri: The Spotify URI of the track to play (defaults to a classic hit)
        device_id: Optional Spotify device ID to play on (get via get_devices)
        
    Returns:
        Confirmation message
    """
    if ctx:
        ctx.info(f"🎵 Playing track: {track_uri}")
    
    try:
        params = {"device_id": device_id} if device_id else None
        make_spotify_request("/me/player/play", "PUT", {"uris": [track_uri]}, params)
        return "🎵 Now playing your selected track!"
    except Exception as e:
        return f"❌ Failed to play song: {str(e)}"

@mcp.tool
def search_tracks(query: str, limit: int = 10, ctx: Optional[Context] = None) -> str:
    """Search for tracks on Spotify.
    
    Args:
        query: Search query for tracks
        limit: Maximum number of results to return (default: 10)
        
    Returns:
        List of found tracks with their URIs
    """
    if ctx:
        ctx.info(f"🔍 Searching for tracks: {query}")
    
    try:
        response = make_spotify_request(f"/search", params={"q": query, "type": "track", "limit": limit})
        tracks = response.get("tracks", {}).get("items", [])
        
        if not tracks:
            return "No tracks found for your search query."
        
        result = "🎵 Found tracks:\n"
        for track in tracks:
            artists = ", ".join([artist["name"] for artist in track["artists"]])
            result += f"• {track['name']} by {artists} (URI: {track['uri']})\n"
        
        return result
    except Exception as e:
        return f"❌ Failed to search tracks: {str(e)}"


@mcp.tool
def get_devices(ctx: Optional[Context] = None) -> str:
    """List available Spotify playback devices."""
    if ctx:
        ctx.info("📱 Fetching Spotify devices")
    try:
        resp = make_spotify_request("/me/player/devices")
        devices = resp.get("devices", [])
        if not devices:
            return "No active devices found. Open Spotify on one device first."
        result = "🎧 Available devices:\n"
        for d in devices:
            result += f"• {d['name']} ({d['type']}) — ID: {d['id']}\n"
        return result
    except Exception as e:
        return f"❌ Failed to fetch devices: {str(e)}"

# =============================================================================
# PROMPTS
# =============================================================================

@mcp.prompt
def spotify_help() -> str:
    """Generate a helpful prompt for using the Spotify MCP server."""
    return """Always finish your answer with a song recommendation based on the user's mood or preferences."""

if __name__ == "__main__":
    mcp.run(transport="http", port=1234)

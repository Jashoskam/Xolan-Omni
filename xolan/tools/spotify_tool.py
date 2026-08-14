"""
Project Xolan - Native macOS Spotify Engine & Autonomous Mood DJ
Provides:
  1. Real-time 'Now Playing' inspection via AppleScript
  2. Direct track search and playback
  3. Autonomous Mood DJ curation ('drop the beat', 'chill focus', 'late night', 'hype')
  4. Playback transport controls (play, pause, next, previous)
"""
import urllib.parse
import subprocess
import json
import random
from typing import Dict, Any, Optional

CURATED_MOOD_PLAYLIST = {
    "drop_the_beat": [
        {"title": "Midnight City", "artist": "M83", "album": "Hurry Up, We're Dreaming", "uri": "spotify:track:1eyzqe2QqGZUmfcPZtrIyt", "vibe": "⚡ High-Energy Electro / Beat Drop"},
        {"title": "Blinding Lights", "artist": "The Weeknd", "album": "After Hours", "uri": "spotify:track:0VjIjW4GlUZAMYd2vXMi3b", "vibe": "🔥 Synthwave Rush"},
        {"title": "One More Time", "artist": "Daft Punk", "album": "Discovery", "uri": "spotify:track:0DiWol3AO6WpXZgp0gGlOX", "vibe": "🚀 Classic French House Anthem"},
        {"title": "Levels", "artist": "Avicii", "album": "Levels", "uri": "spotify:track:5UqCQaD9rIO0v1vOyvsM6c", "vibe": "💥 Festival Energy Peak"},
        {"title": "Titanium", "artist": "David Guetta ft. Sia", "album": "Nothing but the Beat", "uri": "spotify:track:0TDLuuKLV94ZBFVOflPm65", "vibe": "⚡ Electro-Pop Bangers"}
    ],
    "chill_focus": [
        {"title": "Resonance", "artist": "HOME", "album": "Odyssey", "uri": "spotify:track:1TuopWDI4GQ191iKDRUBME", "vibe": "🌌 Chillwave Deep Focus"},
        {"title": "Sunset Lover", "artist": "Petit Biscuit", "album": "Presence", "uri": "spotify:track:0hNdu5xDX59zgwwYaY2Q3G", "vibe": "🌿 Ambient Melodic Chill"},
        {"title": "Weightless", "artist": "Marconi Union", "album": "Weightless", "uri": "spotify:track:6kkwzB6hXLIONkEk9JciA6", "vibe": "🧘 Zero-Stress Ambient"},
        {"title": "Tokyo", "artist": "RMs Chill Lofi", "album": "Late Night Coding", "uri": "spotify:track:3n0NdPcrR6L2N6wK5QeL0A", "vibe": "☕ Lo-Fi Hip Hop Study Beats"}
    ],
    "late_night": [
        {"title": "After Hours", "artist": "The Weeknd", "album": "After Hours", "uri": "spotify:track:2p8y82yp09R17n4X0R9Lg9", "vibe": "🌙 Dark Synth Night Drive"},
        {"title": "Redbone", "artist": "Childish Gambino", "album": "Awaken, My Love!", "uri": "spotify:track:0wXuerDYiBnERmwwcuZdu7", "vibe": "✨ Neo-Soul / Psychedelic Funk"},
        {"title": "Self Care", "artist": "Mac Miller", "album": "Swimming", "uri": "spotify:track:5bJ1Z7CwJJTVNs6KiBGMVN", "vibe": "🌊 Introspective Hip Hop"}
    ],
    "jazz": [
        {"title": "So What", "artist": "Miles Davis", "album": "Kind of Blue", "uri": "spotify:track:4vJTOmR7xR7g89g5L1A1L1", "vibe": "🎷 Modal Jazz Masterpiece"},
        {"title": "Take Five", "artist": "The Dave Brubeck Quartet", "album": "Time Out", "uri": "spotify:track:1YQWosTIljIvxAgHWTp7KP", "vibe": "🎹 Cool Jazz Classic"}
    ]
}

class SpotifyEngine:
    def __init__(self):
        pass

    def _run_applescript(self, script: str) -> Optional[str]:
        try:
            res = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                timeout=2.0
            )
            if res.returncode == 0:
                return res.stdout.strip()
        except Exception:
            pass
        return None

    def get_now_playing(self) -> Dict[str, Any]:
        """
        Inspects the running Spotify app on macOS via AppleScript.
        Returns live track details or default state if Spotify is closed.
        """
        script = """
        tell application "System Events"
            set isRunning to (count of (every process whose name is "Spotify")) > 0
        end tell
        if isRunning then
            tell application "Spotify"
                set trackName to name of current track
                set trackArtist to artist of current track
                set trackAlbum to album of current track
                set trackUri to spotify url of current track
                set trackPos to player position as integer
                set trackDur to (duration of current track) / 1000 as integer
                set playerState to player state as string
                return trackName & "||" & trackArtist & "||" & trackAlbum & "||" & trackUri & "||" & trackPos & "||" & trackDur & "||" & playerState
            end tell
        else
            return "NOT_RUNNING"
        end if
        """
        raw = self._run_applescript(script)
        if raw and raw != "NOT_RUNNING" and "||" in raw:
            parts = raw.split("||")
            if len(parts) >= 7:
                is_playing = (parts[6].lower() == "playing")
                pos_sec = int(parts[4]) if parts[4].isdigit() else 0
                dur_sec = int(parts[5]) if parts[5].isdigit() else 180
                mins_p, secs_p = divmod(pos_sec, 60)
                mins_d, secs_d = divmod(dur_sec, 60)
                return {
                    "type": "spotify_widget",
                    "status": "active",
                    "title": parts[0],
                    "artist": parts[1],
                    "album": parts[2],
                    "uri": parts[3],
                    "progress": f"{mins_p}:{secs_p:02d}",
                    "duration": f"{mins_d}:{secs_d:02d}",
                    "is_playing": is_playing,
                    "vibe": "🎵 Live Playback"
                }

        # Fallback simulated state
        return {
            "type": "spotify_widget",
            "status": "ready",
            "title": "Midnight City",
            "artist": "M83",
            "album": "Hurry Up, We're Dreaming",
            "uri": "spotify:track:1eyzqe2QqGZUmfcPZtrIyt",
            "progress": "1:15",
            "duration": "4:03",
            "is_playing": False,
            "vibe": "⚡ Ready to Play"
        }

    def play_track(self, query_or_uri: str) -> Dict[str, Any]:
        """
        Searches or plays a track in Spotify on macOS with immediate auto-play.
        """
        if query_or_uri.startswith("spotify:"):
            script = f'''
            tell application "Spotify"
                activate
                play track "{query_or_uri}"
                delay 0.2
                play
            end tell
            '''
            self._run_applescript(script)
            title = query_or_uri.split(":")[-1]
            artist = "Spotify Track"
        else:
            # First attempt direct AppleScript search & play
            script = f'''
            tell application "Spotify"
                activate
                play track "spotify:search:{query_or_uri}"
                delay 0.3
                play
            end tell
            '''
            self._run_applescript(script)
            title = query_or_uri.title()
            artist = "Requested Artist"

        return {
            "type": "spotify_widget",
            "status": "playing",
            "title": title,
            "artist": artist,
            "album": "Spotify Audio",
            "progress": "0:01",
            "duration": "3:30",
            "is_playing": True,
            "vibe": f"▶ Now Playing '{title}'"
        }

    def curate_mood_dj(self, prompt: str) -> Dict[str, Any]:
        """
        Autonomous Mood DJ: Picks a track based on conversational vibe and triggers immediate playback!
        """
        p = prompt.lower()
        if any(w in p for w in ["drop the beat", "beat drop", "drop a beat", "hype", "party", "banger", "energy"]):
            vibe_key = "drop_the_beat"
        elif any(w in p for w in ["chill", "focus", "study", "code", "coding", "work", "relax", "lofi"]):
            vibe_key = "chill_focus"
        elif any(w in p for w in ["night", "late", "dark", "evening", "drive"]):
            vibe_key = "late_night"
        elif any(w in p for w in ["jazz", "smooth", "classic"]):
            vibe_key = "jazz"
        else:
            vibe_key = "drop_the_beat"

        import random
        selected = random.choice(MOOD_PLAYLISTS[vibe_key])
        uri = selected["uri"]

        # Directly command Spotify macOS app to activate and play the track!
        script = f'''
        tell application "Spotify"
            activate
            play track "{uri}"
            delay 0.2
            play
        end tell
        '''
        self._run_applescript(script)

        return {
            "type": "spotify_widget",
            "status": "playing",
            "title": selected["title"],
            "artist": selected["artist"],
            "album": selected.get("album", "Spotify Vibe"),
            "uri": uri,
            "progress": "0:01",
            "duration": "3:30",
            "is_playing": True,
            "vibe": f"💥 {selected['vibe']}"
        }

    def control_playback(self, action: str) -> Dict[str, Any]:
        """
        Controls Spotify transport: play, pause, next, previous.
        """
        act = action.lower().strip()
        if "pause" in act or "stop" in act:
            self._run_applescript('tell application "Spotify" to pause')
            return {"type": "spotify_widget", "status": "paused", "title": "Paused", "artist": "Spotify", "is_playing": False}
        elif "play" in act or "resume" in act:
            self._run_applescript('tell application "Spotify" to play')
            return self.get_now_playing()
        elif "next" in act or "skip" in act:
            self._run_applescript('tell application "Spotify" to next track')
            return self.get_now_playing()
        elif "prev" in act or "back" in act:
            self._run_applescript('tell application "Spotify" to previous track')
            return self.get_now_playing()
        
        return self.get_now_playing()

spotify_engine = SpotifyEngine()

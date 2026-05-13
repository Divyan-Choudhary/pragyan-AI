def handle_command(text):
    """Parse short voice control commands from user input."""
    if not text:
        return None

    normalized = text.lower().strip()

    if "stop" in normalized or "pause" in normalized:
        return {
            "response": "Voice muted and speech stopped.",
            "enabled": False,
            "stop_now": True
        }

    if "start" in normalized or "resume" in normalized:
        return {
            "response": "Voice unmuted.",
            "enabled": True
        }

    if "2x" in normalized or "double speed" in normalized:
        return {
            "response": "Speech speed set to 2x.",
            "speech_rate": 250
        }

    if "normal speed" in normalized or "normal" in normalized:
        return {
            "response": "Speech speed set to normal.",
            "speech_rate": 150
        }

    return None

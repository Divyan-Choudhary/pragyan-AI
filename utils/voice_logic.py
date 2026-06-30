import io
import tempfile
import threading
import logging
import speech_recognition as sr
import pyttsx3
from pydub import AudioSegment

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_engine = None
_engine_lock = threading.Lock()


def _get_engine(rate: int = 150):
    global _engine
    with _engine_lock:
        if _engine is None:
            _engine = pyttsx3.init()
        _engine.setProperty('rate', rate)
        return _engine


def stop_speech():
    """Stop any currently playing local speech audio."""
    with _engine_lock:
        if _engine is not None:
            try:
                _engine.stop()
            except Exception as e:
                logger.error(f"Failed to stop speech engine: {e}")


def transcribe_audio(audio_bytes: bytes) -> str:
    """
    Transcribes raw audio bytes (typically from Streamlit's st.audio_input)
    into text using speech_recognition.
    """
    logger.info("Transcribing audio...")
    recognizer = sr.Recognizer()

    with io.BytesIO(audio_bytes) as source_io:
        try:
            with sr.AudioFile(source_io) as source:
                audio_data = recognizer.record(source)
        except Exception:
            source_io.seek(0)
            audio_segment = AudioSegment.from_file(source_io)
            with io.BytesIO() as wav_io:
                audio_segment.export(wav_io, format="wav")
                wav_io.seek(0)
                with sr.AudioFile(wav_io) as source:
                    audio_data = recognizer.record(source)

    try:
        try:
            text = recognizer.recognize_sphinx(audio_data)
            logger.info("Transcribed using local Sphinx engine.")
            return text
        except (sr.UnknownValueError, sr.RequestError):
            logger.info(
                "Sphinx unavailable or failed, falling back to Google Web Speech API.")
            try:
                return recognizer.recognize_google(audio_data)
            except sr.UnknownValueError:
                logger.error("Google Speech API could not understand audio")
                return ""
            except sr.RequestError as google_error:
                logger.error(f"Google Speech API failed: {google_error}")
                return ""
    except sr.UnknownValueError:
        logger.error("Speech Recognition could not understand audio")
        return ""
    except sr.RequestError as e:
        logger.error(
            f"Could not request results from Speech Recognition service; {e}")
        return ""


def generate_tts(
        text: str,
        is_speaking: bool = True,
        speech_rate: int = 150) -> str:
    """
    Generates TTS audio from text using pyttsx3 and returns the path to a WAV file.
    """
    logger.info("Generating TTS audio...")
    if not text or not is_speaking:
        return ""

    try:
        engine = _get_engine(rate=speech_rate)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as output_file:
            output_path = output_file.name

        engine.save_to_file(text, output_path)
        engine.runAndWait()
        return output_path
    except Exception as e:
        logger.error(f"TTS generation failed: {e}")
        return ""


def is_microphone_available() -> bool:
    """Check whether the server can access a microphone device."""
    try:
        with sr.Microphone():
            return True
    except Exception as exc:
        logger.warning(f"Microphone unavailable: {exc}")
        return False


def listen_from_mic(timeout: int = 5, phrase_time_limit: int = 6) -> str:
    """Listen from the server's microphone and return recognized text."""
    try:
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            logger.info("Listening for voice input...")
            recognizer.adjust_for_ambient_noise(source, duration=0.7)
            audio = recognizer.listen(
                source,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit)

        try:
            text = recognizer.recognize_google(audio)
            logger.info(f"Recognized voice command: {text}")
            return text.lower().strip()
        except sr.UnknownValueError:
            logger.warning("Could not understand audio input.")
            return ""
        except sr.RequestError as exc:
            logger.error(f"Speech recognition request failed: {exc}")
            return ""

    except Exception as exc:
        logger.error(f"Microphone listening failed: {exc}")
        return ""


def speak(text: str, is_speaking: bool = True, speech_rate: int = 150) -> None:
    """
    Speak text locally using the installed TTS engine.
    """
    if not text or not is_speaking:
        return

    try:
        engine = _get_engine(rate=speech_rate)
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        logger.error(f"Voice speak failed: {e}")

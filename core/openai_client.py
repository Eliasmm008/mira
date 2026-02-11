"""MIRA OpenAI Client — Voice assistant pipeline: STT → LLM → TTS."""

import asyncio
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np
import openai

from .config import config

client = openai.AsyncOpenAI(api_key=config.OPENAI_API_KEY)

SYSTEM_PROMPT = """You are MIRA, a smart classroom assistant. 
Answer briefly and clearly for school students.
If the question is about studying — help understand the concept, don't give ready answers.
Answer in the same language the student uses."""


async def transcribe_audio(audio_path: str) -> str:
    """Transcribe audio via Whisper API."""
    with open(audio_path, "rb") as audio_file:
        transcript = await client.audio.transcriptions.create(
            model=config.WHISPER_MODEL,
            file=audio_file,
            language="ru"
        )
    return transcript.text


async def get_response(question: str) -> str:
    """Get answer from GPT-5 nano."""
    response = await client.chat.completions.create(
        model=config.OPENAI_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        max_tokens=300,
        temperature=0.7,
    )
    return response.choices[0].message.content


async def text_to_speech(text: str) -> bytes:
    """Generate speech via TTS API."""
    response = await client.audio.speech.create(
        model=config.TTS_MODEL,
        voice=config.TTS_VOICE,
        input=text,
    )
    return response.content


def record_audio(duration: int = None) -> str:
    """Record audio from USB microphone using arecord."""
    duration = duration or config.AUDIO_RECORD_SECONDS
    output_path = tempfile.mktemp(suffix=".wav")
    subprocess.run(
        [
            "arecord",
            "-D", config.AUDIO_DEVICE,
            "-f", "S16_LE",
            "-r", str(config.AUDIO_SAMPLE_RATE),
            "-c", "1",
            "-d", str(duration),
            output_path,
        ],
        check=True,
        capture_output=True,
    )
    return output_path


def play_audio(audio_path: str):
    """Play audio through speaker."""
    subprocess.run(["aplay", audio_path], check=True, capture_output=True)


async def voice_assistant(audio_path: str = None) -> dict:
    """Full voice assistant pipeline: Record → STT → LLM → TTS → Play.
    
    Returns dict with question, answer, and audio_path for dashboard display.
    """
    # 1. Record if no audio provided
    if audio_path is None:
        audio_path = record_audio()

    # 2. Transcribe
    question = await transcribe_audio(audio_path)
    print(f"[MIRA] Question: {question}")

    # 3. Generate answer
    answer = await get_response(question)
    print(f"[MIRA] Answer: {answer}")

    # 4. Text-to-speech
    audio_bytes = await text_to_speech(answer)

    # 5. Save and play
    output_path = tempfile.mktemp(suffix=".mp3")
    with open(output_path, "wb") as f:
        f.write(audio_bytes)

    play_audio(output_path)

    return {
        "question": question,
        "answer": answer,
        "audio_path": output_path,
    }

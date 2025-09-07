#!/usr/bin/env python3
"""
Demo script using OpenAI Whisper (open-source STT)
No API keys needed - runs locally!
"""
from pathlib import Path
import whisper
import numpy as np
import soundfile as sf

def whisper_stt_demo(audio_file_path: str, model_size: str = "base"):
    """
    Takes: Audio file (WAV, MP3, etc.)
    Returns: Transcribed text
    Uses: OpenAI Whisper (runs locally, no API key)
    """
    
    print("🎤 WHISPER STT DEMO (Open Source)")
    print(f"Input: Audio file '{audio_file_path}'")
    print(f"Model: {model_size}")
    
    # Step 1: Load Whisper model
    print("🔄 Loading Whisper model...")
    try:
        model = whisper.load_model(model_size)
        print(f"✅ Whisper {model_size} model loaded")
    except Exception as e:
        print(f"❌ Failed to load model: {e}")
        return None
    
    # Step 2: Check if audio file exists
    if not Path(audio_file_path).exists():
        print(f"❌ Audio file not found: {audio_file_path}")
        return None
    
    # Step 3: Transcribe audio
    print("🔄 Transcribing audio...")
    try:
        result = model.transcribe(audio_file_path)
        
        # Extract results
        text = result["text"].strip()
        language = result["language"]
        
        print(f"📝 Transcribed text: '{text}'")
        print(f"🌍 Detected language: {language}")
        
        # Show segments with timestamps if available
        if "segments" in result:
            print("\n⏰ Segments:")
            for segment in result["segments"][:3]:  # Show first 3 segments
                start = segment["start"]
                end = segment["end"]
                segment_text = segment["text"].strip()
                print(f"  {start:.1f}s - {end:.1f}s: '{segment_text}'")
        
        return text
        
    except Exception as e:
        print(f"❌ Transcription failed: {e}")
        return None

def create_test_audio(filename: str = "test_audio.wav"):
    """
    Creates a simple test audio file for demonstration
    """
    print(f"🎵 Creating test audio file: {filename}")
    
    # Generate simple sine wave (beep sound)
    sample_rate = 22050
    duration = 2.0  # 2 seconds
    frequency = 440  # A4 note
    
    t = np.linspace(0, duration, int(sample_rate * duration))
    audio_data = 0.3 * np.sin(2 * np.pi * frequency * t)
    
    # Save as WAV file
    sf.write(filename, audio_data, sample_rate)
    print(f"✅ Test audio created: {filename}")
    
    return filename

def simulate_whisper_with_microphone():
    """
    Shows how you'd use Whisper with real microphone input
    """
    print("\n🎭 MICROPHONE SIMULATION")
    print("In real usage, you'd:")
    print("1. Record from microphone: pyaudio, sounddevice")
    print("2. Save temporary WAV file")
    print("3. Pass to Whisper for transcription")
    print("4. Get text result instantly")
    
    # Simulate what would happen
    simulated_speech = "[User speaks: 'Hello there']"
    simulated_result = "Hello there"
    
    print(f"🎤 Microphone input: {simulated_speech}")
    print(f"📝 Whisper output: '{simulated_result}'")
    
    return simulated_result

if __name__ == "__main__":
    print("🚀 Whisper STT Demo")
    print("Install: pip install openai-whisper soundfile numpy")
    print("-" * 50)
    
    # Option 1: Use existing audio file
    audio_file = "sample_audio.wav"
    
    if Path(audio_file).exists():
        print(f"Found existing audio file: {audio_file}")
        result = whisper_stt_demo(audio_file)
    else:
        print("No audio file found, creating test audio...")
        test_file = create_test_audio()
        print("\n⚠️  Note: Test audio is just a beep, not speech")
        print("For real testing, record yourself saying something and save as WAV")
        
        # Show microphone simulation instead
        result = simulate_whisper_with_microphone()
    
    print(f"\n🏁 Final transcription: '{result}'")
    print("\n💡 Whisper Models (by size/accuracy):")
    print("   tiny    - Fastest, least accurate")
    print("   base    - Good balance (recommended)")
    print("   small   - Better accuracy")
    print("   medium  - Even better")
    print("   large   - Best accuracy, slowest")
#!/usr/bin/env python3
"""
Interactive Whisper Demo - File or Live Input
"""
import os
from pathlib import Path
import tempfile
import whisper
import sounddevice as sd
import soundfile as sf

def record_audio(duration=5, sample_rate=16000):
    """
    Record audio from microphone
    """
    print(f"🎤 Recording for {duration} seconds... Speak now!")
    print("3... 2... 1... GO!")
    
    # Record audio
    audio_data = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype='float32'
    )
    sd.wait()  # Wait until recording is finished
    
    print("✅ Recording finished!")
    return audio_data, sample_rate

def transcribe_file(file_path, model):
    """
    Transcribe existing audio file
    """
    print(f"🔄 Transcribing file: {file_path}")
    
    if not Path(file_path).exists():
        print(f"❌ File not found: {file_path}")
        return None
    
    try:
        result = model.transcribe(file_path)
        return result["text"].strip()
    except Exception as e:
        print(f"❌ Transcription failed: {e}")
        return None

def transcribe_live(model, duration=5):
    """
    Record from microphone and transcribe
    """
    # Record audio
    audio_data, sample_rate = record_audio(duration)
    
    # Save to temporary file
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
        temp_path = temp_file.name
        sf.write(temp_path, audio_data, sample_rate)
    
    print("🔄 Transcribing recording...")
    
    try:
        # Transcribe temporary file
        result = model.transcribe(temp_path)
        text = result["text"].strip()
        
        # Clean up temporary file
        os.unlink(temp_path)
        
        return text
    except Exception as e:
        # Clean up on error
        if os.path.exists(temp_path):
            os.unlink(temp_path)
        print(f"❌ Transcription failed: {e}")
        return None

def main():
    """
    Main function to start the demo
    """
    print("🚀 Interactive Whisper Demo")
    print("=" * 40)
    
    # Load Whisper model
    print("🔄 Loading Whisper model...")
    try:
        model = whisper.load_model("base")
        print("✅ Whisper model loaded!")
    except Exception as e:
        print(f"❌ Failed to load Whisper: {e}")
        return
    
    while True:
        print("\n📋 Choose input method:")
        print("1. Analyze existing audio file")
        print("2. Record live audio from microphone")
        print("3. Quit")
        
        choice = input("\nEnter choice (1/2/3): ").strip()
        
        if choice == "1":
            # File input
            file_path = input("Enter audio file path: ").strip()
            text = transcribe_file(file_path, model)
            
        elif choice == "2":
            # Live input
            duration = input("Recording duration in seconds (default 5): ").strip()
            try:
                duration = int(duration) if duration else 5
            except ValueError:
                duration = 5
            
            text = transcribe_live(model, duration)
            
        elif choice == "3":
            print("👋 Goodbye!")
            break
            
        else:
            print("❌ Invalid choice. Please enter 1, 2, or 3.")
            continue
        
        # Display results
        if text:
            print(f"\n📝 Transcription: '{text}'")
        else:
            print("\n❌ No transcription available")
        
        print("-" * 40)

if __name__ == "__main__":
    main()
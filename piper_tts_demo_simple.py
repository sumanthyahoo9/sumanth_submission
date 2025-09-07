#!/usr/bin/env python3
"""
Clean Piper TTS Demo - Updated for local voice models
"""

import subprocess
from pathlib import Path

def piper_tts_demo(text: str, output_file: str = "output_speech.wav"):
    """
    Takes: Text string
    Returns: Audio file (WAV)
    Uses: Local Piper voice model in voices/ folder
    """
    
    print("🔊 PIPER TTS DEMO")
    print(f"Input: '{text}'")
    print(f"Output: {output_file}")
    
    # Check if voice model exists
    voice_model = Path("voices/en_US-lessac-medium.onnx")
    
    if not voice_model.exists():
        print("❌ Voice model not found!")
        print("Please download to voices/ folder:")
        print("  en_US-lessac-medium.onnx")
        print("  en_US-lessac-medium.onnx.json")
        return None
    
    # Generate speech using Piper
    print("🔄 Generating speech...")
    try:
        cmd = [
            "piper",
            "-m", str(voice_model),
            "--length-scale", "1.5",
            "-f", output_file,
        ]
        
        # Run: echo "text" | piper -m model.onnx -f output.wav
        result = subprocess.run(
            cmd,
            input=text,
            text=True,
            capture_output=True,
            check=True
        )
        
        # Check if the output file was created
        if Path(output_file).exists():
            file_size = Path(output_file).stat().st_size
            print("✅ Speech generated!")
            print(f"🎵 File: {output_file} ({file_size} bytes)")
            print("🎧 Play the file to hear the speech!")
            return output_file
        else:
            print("❌ No output file created")
            return None
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Piper failed: {e}")
        print(f"Error: {e.stderr}")
        return None
    except FileNotFoundError:
        print("❌ Piper command not found")
        print("Install: pip install piper-tts")
        return None

if __name__ == "__main__":
    # Test the TTS
    TEST_TEXT = "Hello there... got it"
    
    print("🚀 Testing Piper TTS")
    print("-" * 30)
    
    result = piper_tts_demo(TEST_TEXT)
    
    if result:
        print(f"\n🏁 Success! Generated: {result}")
        print("🎧 Play with: afplay output_speech.wav (macOS)")
    else:
        print("\n❌ TTS generation failed")
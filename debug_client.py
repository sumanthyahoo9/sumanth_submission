#!/usr/bin/env python3
"""
FIXED CLIENT - Properly sends audio data to LiveKit
The debug showed LiveKit receives zeros - this fixes the transmission
"""
import os
import asyncio
import time
import sounddevice as sd
import numpy as np
import soundfile as sf
from livekit import api, rtc

# LiveKit configuration
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey"
API_SECRET = "secret"
ROOM_NAME = "voice-demo-room"
SAMPLE_RATE = 16000

class FixedAudioClient:
    """
    Audio client
    """
    def __init__(self):
        self.frame_count = 0
        self.source = None

    async def audio_publisher_task(self, room):
        """Fixed audio publishing with proper data handling"""
        print("🎤 Setting up FIXED audio publishing...")
        
        # Create audio source
        self.source = rtc.AudioSource(SAMPLE_RATE, 1)
        track = rtc.LocalAudioTrack.create_audio_track("microphone", self.source)
        options = rtc.TrackPublishOptions()
        options.source = rtc.TrackSource.SOURCE_MICROPHONE
        
        await room.local_participant.publish_track(track, options)
        print("✅ Audio track published")
        
        def audio_callback(indata, frames, time, status):
            """FIXED audio callback with proper data handling"""
            if status:
                print(f"⚠️ Audio status: {status}")
            
            # Get mono audio (float32 from sounddevice)
            audio_mono = indata[:, 0].copy()  # Make a copy to avoid memory issues
            self.frame_count += 1
            
            # Show stats every 100 frames
            if self.frame_count % 100 == 0:
                original_max = np.max(np.abs(audio_mono))
                print(f"🎤 Frame #{self.frame_count}: Original max amplitude = {original_max:.6f}")
            
            # Convert to int16 (LiveKit expects 16-bit audio)
            # CRITICAL FIX: Ensure proper conversion and range
            audio_int16 = np.clip(audio_mono * 32767.0, -32767, 32767).astype(np.int16)
            
            # CRITICAL FIX: Create frame with exact size and proper data copying
            try:
                # Create frame
                num_samples = len(audio_int16)
                audio_frame = rtc.AudioFrame.create(SAMPLE_RATE, 1, num_samples)
                
                # CRITICAL: Copy data correctly using numpy buffer view
                frame_buffer = np.frombuffer(audio_frame.data, dtype=np.int16)
                frame_buffer[:num_samples] = audio_int16
                
                # Send frame asynchronously
                asyncio.create_task(self.source.capture_frame(audio_frame))
                
                # Debug verification every 100 frames
                if self.frame_count % 100 == 0:
                    converted_max = np.max(np.abs(audio_int16))
                    print(f"   Converted max = {converted_max} (should be ~{int(original_max * 32767)})")
                    
            except Exception as e:
                if self.frame_count % 100 == 0:
                    print(f"❌ Frame error: {e}")
        
        # Start audio stream with proper settings
        print("🎙️ Starting microphone capture...")
        stream = sd.InputStream(
            callback=audio_callback,
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype=np.float32,
            blocksize=480,  # 30ms frames
            latency='low'
        )
        
        with stream:
            print("✅ MICROPHONE ACTIVE!")
            print("🎯 Audio should now transmit properly to LiveKit")
            print("🗣️ SPEAK NOW - Check if received files have data!")
            
            # Keep streaming
            while True:
                await asyncio.sleep(1)

async def main():
    """
    Main function to run
    """
    print("🔧 FIXED Audio Client")
    print("=" * 30)
    print("🎯 Fixes the zero-audio transmission issue")
    print("🔍 Proper int16 conversion and frame copying")
    print("=" * 30)
    
    # Generate token
    token = api.AccessToken(API_KEY, API_SECRET) \
        .with_identity("fixed-client") \
        .with_grants(api.VideoGrants(
            room_join=True,
            room=ROOM_NAME,
            can_publish=True
        )).to_jwt()
    
    room = rtc.Room()
    client = FixedAudioClient()
    
    @room.on("connected")
    def on_connected():
        print(f"🔗 Connected to room: {ROOM_NAME}")
    
    @room.on("participant_connected")
    def on_participant_connected(participant):
        print(f"👤 Participant joined: {participant.identity}")
    
    try:
        print(f"🔌 Connecting to {LIVEKIT_URL}...")
        await room.connect(LIVEKIT_URL, token)
        
        print("\n" + "="*50)
        print("🎤 FIXED CLIENT READY")
        print("="*50)
        print("📋 Test Plan:")
        print("1. Start debug_audio_corruption.py in another terminal")
        print("2. Speak into microphone")
        print("3. Check if received_*.wav files now have audio data")
        print("4. Compare amplitudes in terminal output")
        print("\nPress Ctrl+C to stop")
        print("="*50)
        
        # Start fixed audio publishing
        await client.audio_publisher_task(room)
        
    except KeyboardInterrupt:
        print("\n⏹️ Stopping fixed client...")
    finally:
        await room.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
SIMPLE Audio track Corruption Debugger
"""
import os
import asyncio
import time
import logging
import numpy as np
import soundfile as sf
from livekit import api, rtc

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# LiveKit configuration
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey"
API_SECRET = "secret"
ROOM_NAME = "voice-demo-room"

class SimpleAudioDebugger:
    """
    Audio debugger
    """
    def __init__(self):
        self.frame_count = 0
        self.debug_dir = f"debug_simple_{int(time.time())}"
        os.makedirs(self.debug_dir, exist_ok=True)
        print(f"🔍 Debug files: {self.debug_dir}/")

    async def process_audio_track(self, track):
        """Process audio track using AudioStream"""
        print("🎧 Starting audio stream processing...")
        
        try:
            audio_stream = rtc.AudioStream(track)
            
            async for event in audio_stream:
                frame = event.frame
                self.frame_count += 1
                
                # Print basic stats for every frame
                if hasattr(frame, 'data') and frame.data:
                    # Convert frame data to numpy
                    audio_data = bytes(frame.data)
                    audio_np = np.frombuffer(audio_data, dtype=np.int16)
                    
                    if len(audio_np) > 0:
                        max_amp = np.max(np.abs(audio_np))
                        mean_amp = np.mean(np.abs(audio_np))
                        
                        print(f"🔊 Frame #{self.frame_count}: max={max_amp}, mean={mean_amp:.2f}, size={len(audio_np)}")
                        
                        # Save every 20th frame
                        if self.frame_count % 20 == 0:
                            filename = f"{self.debug_dir}/received_{self.frame_count:04d}.wav"
                            sf.write(filename, audio_np, 16000)
                            print(f"   💾 Saved: {filename}")
                        
                        # Check for corruption
                        if max_amp < 100:  # Very quiet = likely corrupted
                            print(f"   ⚠️ CORRUPTION DETECTED: amplitude too low ({max_amp})")
                        elif max_amp > 20000:  # Normal range
                            print(f"   ✅ Good amplitude: {max_amp}")
                    
        except Exception as e:
            print(f"❌ Audio stream error: {e}")

async def main():
    """
    Main function to run
    """
    print("🔍 SIMPLE Audio Corruption Debugger")
    print("=" * 45)
    
    # Generate token
    token = api.AccessToken(API_KEY, API_SECRET) \
        .with_identity("simple-debugger") \
        .with_grants(api.VideoGrants(
            room_join=True,
            room=ROOM_NAME,
            can_subscribe=True
        )).to_jwt()
    
    room = rtc.Room()
    debugger = SimpleAudioDebugger()
    
    @room.on("track_subscribed")
    def on_track_subscribed(track, publication, participant):
        print(f"👤 Track subscribed from: {participant.identity}")
        if isinstance(track, rtc.RemoteAudioTrack):
            # Start processing the audio track
            asyncio.create_task(debugger.process_audio_track(track))
    
    @room.on("connected")
    def on_connected():
        print(f"🔗 Connected to room: {ROOM_NAME}")
        print("🎤 Start debug_client.py and speak!")
    
    try:
        await room.connect(LIVEKIT_URL, token)
        
        print("\n🎧 WAITING FOR AUDIO...")
        print("Start debug_client.py in another terminal")
        
        # Keep running
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\n⏹️ Stopping...")
    finally:
        await room.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
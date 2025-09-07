#!/usr/bin/env python3
"""
Audio Publisher - Publishes REAL microphone audio to LiveKit room
Fixed version that actually captures audio from microphone
"""
import time
import asyncio
import logging
import numpy as np
import traceback
import sounddevice as sd
from livekit import api, rtc

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# LiveKit configuration
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey"
API_SECRET = "secret"
ROOM_NAME = "audio-test-room"
PARTICIPANT_NAME = "audio-publisher"

# Audio configuration
SAMPLE_RATE = 48000
CHANNELS = 1
FRAME_SIZE = 480  # 10ms frames at 48kHz

class MicrophoneCapture:
    """Captures microphone audio and feeds it to LiveKit AudioSource"""
    
    def __init__(self, audio_source):
        self.audio_source = audio_source
        self.is_running = False
        self.stream = None
        self.frame_count = 0
        
    def audio_callback(self, indata, frames, time, status):
        """Callback for sounddevice - captures audio frames"""
        if status:
            logger.warning(f"Audio callback status: {status}")
        
        if self.is_running:
            # Convert float32 to int16 (LiveKit expects int16)
            audio_data = (indata[:, 0] * 32767).astype(np.int16)
            
            # Create audio frame and capture to AudioSource
            audio_frame = rtc.AudioFrame.create(
                sample_rate=SAMPLE_RATE,
                num_channels=CHANNELS,
                samples_per_channel=len(audio_data)
            )
            
            # Copy audio data to the frame
            audio_frame_data = np.frombuffer(audio_frame.data, dtype=np.int16)
            audio_frame_data[:] = audio_data
            
            # Send to LiveKit AudioSource
            self.audio_source.capture_frame(audio_frame)
            
            # Log audio activity every 100 frames (~1 second)
            self.frame_count += 1
            if self.frame_count % 100 == 0:
                volume = np.sqrt(np.mean(audio_data.astype(float) ** 2))
                print(f"🎤 Audio level: {volume:.4f} (frame {self.frame_count})")
    
    def start(self):
        """Start microphone capture"""
        print("🎤 Starting microphone capture...")
        print(f"   Sample rate: {SAMPLE_RATE} Hz")
        print(f"   Channels: {CHANNELS}")
        print(f"   Frame size: {FRAME_SIZE} samples")
        
        self.is_running = True
        
        # Create sounddevice input stream
        self.stream = sd.InputStream(
            callback=self.audio_callback,
            channels=CHANNELS,
            samplerate=SAMPLE_RATE,
            blocksize=FRAME_SIZE,
            dtype=np.float32
        )
        
        self.stream.start()
        print("✅ Microphone capture started!")
        
    def stop(self):
        """Stop microphone capture"""
        print("⏹️ Stopping microphone capture...")
        self.is_running = False
        
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        
        print("✅ Microphone capture stopped!")

async def main():
    """
    Main function - captures real microphone audio and publishes to LiveKit
    """
    print("🎤 REAL Audio Publisher Test")
    print("=" * 35)
    
    # List available audio devices
    print("🔍 Available audio devices:")
    devices = sd.query_devices()
    default_input = sd.default.device[0]
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            marker = " (DEFAULT)" if i == default_input else ""
            print(f"   {i}: {device['name']}{marker}")
    
    print(f"\n🎯 Using device {default_input}: {devices[default_input]['name']}")
    
    # Generate access token
    print("\n🔧 Generating access token...")
    token = api.AccessToken(API_KEY, API_SECRET) \
        .with_identity(PARTICIPANT_NAME) \
        .with_grants(api.VideoGrants(
            room_join=True,
            room=ROOM_NAME,
            can_publish=True,
            can_subscribe=True
        )).to_jwt()
    
    print("✅ Token generated")
    
    # Create room
    room = rtc.Room()
    
    # Set up event handlers
    @room.on("connected")
    def on_connected():
        print("✅ Connected to room!")
        print(f"   Room: {room.name}")
        print(f"   Participant: {room.local_participant.identity}")
    
    @room.on("disconnected") 
    def on_disconnected(reason):
        print(f"🔌 Disconnected: {reason}")
    
    @room.on("participant_connected")
    def on_participant_connected(participant):
        print(f"👤 Participant joined: {participant.identity}")
        print("🎧 They should now hear your microphone!")
    
    @room.on("track_published")
    def on_track_published(publication, participant):
        print(f"📡 Track published: {publication.name} by {participant.identity}")
    
    microphone_capture = None
    
    try:
        # Connect to room
        print(f"\n🔄 Connecting to {LIVEKIT_URL}...")
        await room.connect(LIVEKIT_URL, token)
        
        # Create audio source and track
        print("🎤 Creating audio source...")
        audio_source = rtc.AudioSource(sample_rate=SAMPLE_RATE, num_channels=CHANNELS)
        track = rtc.LocalAudioTrack.create_audio_track("microphone", audio_source)
        
        # Set up microphone capture
        microphone_capture = MicrophoneCapture(audio_source)
        
        # Publish the track
        options = rtc.TrackPublishOptions()
        options.source = rtc.TrackSource.SOURCE_MICROPHONE
        
        print("📡 Publishing microphone track...")
        publication = await room.local_participant.publish_track(track, options)
        print(f"⏱️ Audio publishing started at: {time.time()}")
        
        # Start capturing microphone audio
        microphone_capture.start()
        
        print("\n" + "=" * 50)
        print("📢 MICROPHONE IS LIVE AND CAPTURING!")
        print("🗣️  Speak into your microphone now...")
        print("🔊 Your audio is being captured and published")
        print("💡 Start audio_subscriber.py to hear yourself")
        print("⏹️  Press Ctrl+C to stop")
        print("=" * 50 + "\n")
        
        # Keep running and show status
        status_counter = 0
        while True:
            await asyncio.sleep(1)
            status_counter += 1
            
            # Show room status every 10 seconds
            if status_counter % 10 == 0:
                num_participants = len(room.remote_participants) + 1
                print(f"👥 Room status: {num_participants} participants")
                
                # List published tracks
                for publication in room.local_participant.track_publications.values():
                    if publication.track:
                        print(f"📡 Publishing: {publication.name} ({publication.kind}) - {publication.track.source}")
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping audio publisher...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        traceback.print_exc()
        
    finally:
        # Cleanup
        if microphone_capture:
            microphone_capture.stop()
        
        print("🧹 Disconnecting from room...")
        await room.disconnect()
        print("✅ Disconnected successfully")

if __name__ == "__main__":
    print("🔧 Dependencies check:")
    try:
        print("✅ sounddevice and numpy available")
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("💡 Install with: pip install sounddevice numpy")
        exit(1)
    
    asyncio.run(main())
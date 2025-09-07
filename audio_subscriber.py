#!/usr/bin/env python3
"""
Audio Subscriber - Subscribes to audio from LiveKit room
Tests audio receiving and playback
"""
import time
import asyncio
import logging
import sounddevice as sd
import numpy as np
from livekit import api, rtc

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# LiveKit configuration
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey"
API_SECRET = "secret"
ROOM_NAME = "audio-test-room"
PARTICIPANT_NAME = "audio-subscriber"

async def play_audio_track(track):
    """
    Enhanced play audio track method
    """
    print("Starting audio playback...")
    
    try:
        # Create audio stream from track
        audio_stream = rtc.AudioStream(
            track=track,
            sample_rate=48000,
            num_channels=1
        )
        
        print("Audio stream created, playing through speakers...")
        
        # Process audio frames and play them
        async for event in audio_stream:
            print(f"Audio received at: {time.time()}")
            
            # Access the frame from the event
            frame = event.frame
            
            # Debug: Check frame properties
            print(f"Frame - samples: {frame.samples_per_channel}, channels: {frame.num_channels}, rate: {frame.sample_rate}")
            
            # Try different data interpretations
            try:
                # Try as int16 first
                audio_data = np.frombuffer(frame.data, dtype=np.int16)
                audio_float = audio_data.astype(np.float32) / 32768.0
            except:
                # Try as float32 directly
                audio_float = np.frombuffer(frame.data, dtype=np.float32)
            
            # Ensure correct shape for mono/stereo
            if frame.num_channels == 1 and len(audio_float.shape) == 1:
                audio_output = audio_float
            else:
                audio_output = audio_float.reshape(-1, frame.num_channels)
            
            # Play with explicit device (MacBook Pro Speakers)
            volume = np.max(np.abs(audio_output))
            print(f"Audio volume: {volume:.4f}")

            if volume > 0.001:  # Only play if there's actual audio content
                sd.play(audio_output, samplerate=frame.sample_rate, device=1, blocking=False)
            else:
                print("Silent frame, skipping playback")        
            sd.play(audio_output, samplerate=frame.sample_rate, device=1, blocking=False)
            
    except Exception as e:
        print(f"Audio playback error: {e}")

async def main():
    """
    The main function to run
    """
    print("🔊 Audio Subscriber Test")
    print("=" * 30)
    
    # Generate access token
    print("🔧 Generating access token...")
    token = api.AccessToken(API_KEY, API_SECRET) \
        .with_identity(PARTICIPANT_NAME) \
        .with_grants(api.VideoGrants(
            room_join=True,
            room=ROOM_NAME,
            can_publish=False,  # Only subscribe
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
        print("🎧 Listening for audio tracks...")
    
    @room.on("disconnected")
    def on_disconnected(reason):
        print(f"🔌 Disconnected: {reason}")
    
    @room.on("participant_connected")
    def on_participant_connected(participant):
        print(f"👤 Participant joined: {participant.identity}")
    
    @room.on("participant_disconnected")
    def on_participant_disconnected(participant):
        print(f"👋 Participant left: {participant.identity}")
    
    @room.on("track_published")
    def on_track_published(publication, participant):
        print(f"📡 Track published: {publication.name} by {participant.identity}")
    
    @room.on("track_subscribed")
    def on_track_subscribed(track, publication, participant):
        print(f"🎵 Subscribed to track: {publication.name} from {participant.identity}")
        
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            print("🔊 Audio track received - setting up playback...")
            # Create audio stream and start playback
            asyncio.create_task(play_audio_track(track))
            print("💡 Check your system volume if you can't hear anything")
    
    @room.on("track_unsubscribed")
    def on_track_unsubscribed(track, publication, participant):
        print(f"🔇 Unsubscribed from track: {publication.name} from {participant.identity}")
    
    try:
        # Connect to room
        print(f"🔄 Connecting to {LIVEKIT_URL}...")
        await room.connect(LIVEKIT_URL, token)
        
        print("\n📻 LISTENING FOR AUDIO...")
        print("🎤 Make sure audio_publisher.py is running and speaking")
        print("🔊 Audio from other participants will play through your speakers")
        print("⏹️  Press Ctrl+C to stop\n")
        
        # Keep listening for audio
        while True:
            await asyncio.sleep(1)
            
            # Show room status
            num_participants = len(room.remote_participants) + 1
            num_audio_tracks = 0
            
            # Count audio tracks from remote participants
            for participant in room.remote_participants.values():
                for publication in participant.track_publications.values():
                    if publication.kind == rtc.TrackKind.KIND_AUDIO and publication.subscribed:
                        num_audio_tracks += 1
            
            if num_participants > 1:
                print(f"👥 Participants: {num_participants}, 🎵 Audio tracks: {num_audio_tracks}")
                
                # List subscribed tracks
                for participant in room.remote_participants.values():
                    for publication in participant.track_publications.values():
                        if publication.subscribed:
                            print(f"🎧 Receiving: {publication.name} from {participant.identity}")
            else:
                print("⏳ Waiting for audio publisher to join...")
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping audio subscriber...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
    finally:
        # Cleanup
        print("🧹 Disconnecting...")
        await room.disconnect()
        print("✅ Disconnected successfully")

if __name__ == "__main__":
    asyncio.run(main())
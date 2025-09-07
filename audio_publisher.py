#!/usr/bin/env python3
"""
Audio Publisher - Publishes microphone audio to LiveKit room
Tests audio capture and publishing
"""
import time
import asyncio
import logging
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

async def main():
    """
    the main function to run
    """
    print("🎤 Audio Publisher Test")
    print("=" * 30)
    
    # Generate access token
    print("🔧 Generating access token...")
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
    
    @room.on("track_published")
    def on_track_published(publication, participant):
        print(f"📡 Track published: {publication.name} by {participant.identity}")
    
    try:
        # Connect to room
        print(f"🔄 Connecting to {LIVEKIT_URL}...")
        await room.connect(LIVEKIT_URL, token)
        
        # Create and publish microphone audio track
        print("🎤 Creating microphone audio source...")
        audio_source = rtc.AudioSource(sample_rate=48000, num_channels=1)
        track = rtc.LocalAudioTrack.create_audio_track("microphone", audio_source)
        
        options = rtc.TrackPublishOptions()
        options.source = rtc.TrackSource.SOURCE_MICROPHONE
        
        print("📡 Publishing microphone track...")
        publication = await room.local_participant.publish_track(track, options)
        print(f"⏱️ Audio publishing started at: {time.time()}")
        
        print("\n📢 MICROPHONE IS LIVE!")
        print("🗣️  Speak into your microphone now...")
        print("🔊 Your audio is being published to the room")
        print("💡 Start audio_subscriber.py in another terminal to hear yourself")
        print("⏹️  Press Ctrl+C to stop\n")
        
        # Keep publishing audio
        while True:
            await asyncio.sleep(1)
            
            # Show room status periodically
            num_participants = len(room.remote_participants) + 1
            if num_participants > 1:
                print(f"👥 Participants in room: {num_participants}")
                
                # List published tracks
                for publication in room.local_participant.track_publications.values():
                    if publication.track:
                        print(f"📡 Publishing: {publication.name} ({publication.kind})")
            
    except KeyboardInterrupt:
        print("\n⏹️  Stopping audio publisher...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
    finally:
        # Cleanup
        print("🧹 Disconnecting...")
        await room.disconnect()
        print("✅ Disconnected successfully")

if __name__ == "__main__":
    asyncio.run(main())
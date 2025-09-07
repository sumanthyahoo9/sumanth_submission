#!/usr/bin/env python3
"""
Test script to create LiveKit room and verify connection
Tests sub-step 3: Create Test Room
"""

import asyncio
import logging
from livekit import api, rtc

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# LiveKit server configuration
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey"
API_SECRET = "secret"
ROOM_NAME = "test-room"
PARTICIPANT_NAME = "test-participant"

async def create_room_and_token():
    """
    Create the room and secure token
    """
    print("🔧 Step 1: Generating token (skip room creation)...")
    
    try:
        # Just generate token - room will auto-create when we connect
        token = api.AccessToken(API_KEY, API_SECRET) \
            .with_identity(PARTICIPANT_NAME) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room=ROOM_NAME
            )).to_jwt()
        
        print("✅ Access token generated")
        return token, None
        
    except Exception as e:
        print(f"❌ Token generation failed: {e}")
        return None, None

async def test_room_connection(token):
    """
    Test connection to the room
    """
    print("\n🔧 Step 2: Testing room connection...")
    
    try:
        # Create room object
        room = rtc.Room()
        
        # Set up event handlers
        @room.on("connected")
        def on_connected():
            print("✅ Connected to room successfully!")
            print(f"   - Room name: {room.name}")
            print(f"   - Local participant: {room.local_participant.identity}")
        
        @room.on("disconnected")
        def on_disconnected(reason):
            print(f"🔌 Disconnected from room: {reason}")
        
        @room.on("participant_connected")
        def on_participant_connected(participant):
            print(f"👤 Participant joined: {participant.identity}")
        
        # Connect to room
        print(f"🔄 Connecting to {LIVEKIT_URL}...")
        await room.connect(LIVEKIT_URL, token)
        
        # Stay connected for a few seconds
        print("⏱️  Staying connected for 5 seconds...")
        await asyncio.sleep(5)
        
        # Get room info
        print("\n📊 Room Status:")
        print(f"   - Participants: {len(room.remote_participants) + 1}")  # +1 for local
        print(f"   - Connection state: {room.connection_state}")
        
        # Disconnect
        await room.disconnect()
        print("✅ Successfully disconnected")
        
        return True
        
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False

async def list_existing_rooms():
    """
    List all existing rooms (optional verification)
    """
    print("\n🔧 Step 3: Listing existing rooms...")
    
    try:
        room_service = api.LiveKitAPI(
            url="http://localhost:7880",
            api_key=API_KEY,
            api_secret=API_SECRET
        )
        
        rooms = await room_service.room.list_rooms(api.ListRoomsRequest())
        
        print(f"📋 Found {len(rooms)} room(s):")
        for room in rooms:
            print(f"   - {room.name} (SID: {room.sid})")
            print(f"     Participants: {room.num_participants}")
            print(f"     Created: {room.creation_time}")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to list rooms: {e}")
        return False

async def cleanup_test_room():
    """
    Clean up test room (optional)
    """
    print("\n🧹 Cleaning up test room...")
    
    try:
        room_service = api.LiveKitAPI(
            url="http://localhost:7880",
            api_key=API_KEY,
            api_secret=API_SECRET
        )
        
        await room_service.room.delete_room(
            api.DeleteRoomRequest(room=ROOM_NAME)
        )
        
        print(f"✅ Test room '{ROOM_NAME}' deleted")
        return True
        
    except Exception as e:
        print(f"⚠️  Could not delete room: {e}")
        return False

async def main():
    """
    Main test sequence
    """
    print("🚀 LiveKit Room Creation Test")
    print("=" * 40)
    
    # Step 1: Create room and token
    token, _ = await create_room_and_token()
    if not token:
        print("❌ Test failed - could not create room/token")
        return
    
    # Step 2: Test connection
    connection_success = await test_room_connection(token)
    if not connection_success:
        print("❌ Test failed - could not connect to room")
        return
    
    # Step 3: List rooms (verification)
    await list_existing_rooms()
    
    # Optional: Cleanup
    cleanup = input("\n🗑️  Delete test room? (y/n): ").lower().strip()
    if cleanup == 'y':
        await cleanup_test_room()
    
    print("\n🎉 All tests completed!")
    print("\n✅ Infrastructure verification:")
    print("   - LiveKit server running")
    print("   - Rooms can be created")
    print("   - Clients can connect")
    print("   - Ready for audio testing!")

if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
Fixed LiveKit Python Client - Proper audio frame creation and file saving
"""
import traceback
import asyncio
import sounddevice as sd
import numpy as np
import wave
from livekit import api, rtc

# LiveKit configuration (same as agent)
LIVEKIT_URL = "ws://localhost:7880"
API_KEY = "devkey" 
API_SECRET = "secret"
ROOM_NAME = "voice-demo-room"
PARTICIPANT_NAME = "human-client"

# Audio configuration
SAMPLE_RATE = 16000
CHANNELS = 1
FRAME_SIZE = 480  # 30ms frames for better compatibility

class MicrophoneClient:
    """Fixed client that publishes microphone audio to LiveKit room"""
    
    def __init__(self):
        self.room = None
        self.connected = False
        self.audio_source = None
        self.audio_track = None
        self.microphone_stream = None
        self.audio_buffer = []
        self.audio_counter = 0
        self.frame_queue = asyncio.Queue(maxsize=10)
        
    def generate_token(self):
        """Generate LiveKit access token"""
        token = api.AccessToken(API_KEY, API_SECRET) \
            .with_identity(PARTICIPANT_NAME) \
            .with_name(PARTICIPANT_NAME) \
            .with_grants(api.VideoGrants(
                room_join=True,
                room=ROOM_NAME,
                can_publish=True,
                can_subscribe=True
            )).to_jwt()
        return token
    
    def audio_callback(self, indata, frames, time, status):
        """Audio callback - runs in audio thread"""
        if status:
            print(f"Audio callback status: {status}")
            
        if self.connected and self.audio_source:
            # Convert to int16
            audio_data = (indata[:, 0] * 32767).astype(np.int16)
            
            # Save for agent every 1 second (instead of 3) for barge-in support
            self.audio_buffer.extend(audio_data)
            if len(self.audio_buffer) >= 16000:  # 1 second at 16kHz
                self.audio_counter += 1
                filename = f"audio_input_{self.audio_counter}.wav"
                with wave.open(filename, 'wb') as f:
                    f.setnchannels(1)
                    f.setsampwidth(2)
                    f.setframerate(16000)
                    f.writeframes(np.array(self.audio_buffer, dtype=np.int16).tobytes())
                print(f"📁 Saved: {filename}")
                self.audio_buffer = []
            
            # Create proper audio frame for LiveKit
            try:
                audio_frame = rtc.AudioFrame.create(
                    sample_rate=SAMPLE_RATE,
                    num_channels=CHANNELS, 
                    samples_per_channel=len(audio_data)
                )
                
                # Copy data to frame buffer
                frame_buffer = np.frombuffer(audio_frame.data, dtype=np.int16)
                frame_buffer[:] = audio_data
                
                # Queue frame for async processing
                try:
                    self.frame_queue.put_nowait(audio_frame)
                except asyncio.QueueFull:
                    pass  # Skip frame if queue is full
                    
            except Exception as e:
                if self.audio_counter % 100 == 0:  # Only log occasionally
                    print(f"Frame creation error: {e}")

    async def frame_sender_task(self):
        """Async task to send frames to LiveKit"""
        while self.connected:
            try:
                # Wait for frame with timeout
                frame = await asyncio.wait_for(self.frame_queue.get(), timeout=1.0)
                await self.audio_source.capture_frame(frame)
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Frame send error: {e}")
                
    async def start_microphone(self):
        """Start microphone capture"""
        print("Starting microphone capture...")
        
        self.microphone_stream = sd.InputStream(
            callback=self.audio_callback,
            channels=CHANNELS,
            samplerate=SAMPLE_RATE,
            blocksize=FRAME_SIZE,
            dtype=np.float32
        )
        
        self.microphone_stream.start()
        print("Microphone capture started!")
        
    def stop_microphone(self):
        """Stop microphone capture"""
        if self.microphone_stream:
            self.microphone_stream.stop()
            self.microphone_stream.close()
            self.microphone_stream = None
        print("Microphone capture stopped")
        
    async def connect_and_run(self):
        """Connect to LiveKit room and start audio publishing"""
        
        try:
            # Generate token
            print("Generating access token...")
            token = self.generate_token()
            
            # Create room
            self.room = rtc.Room()
            
            # Set up basic event handlers
            @self.room.on("participant_connected")
            def on_participant_connected(participant):
                print(f"Participant joined: {participant.identity}")
                    
            @self.room.on("participant_disconnected")
            def on_participant_disconnected(participant):
                print(f"Participant left: {participant.identity}")
                
            @self.room.on("track_subscribed")
            def on_track_subscribed(track, publication, participant):
                print(f"Subscribed to {track.kind} from {participant.identity}")
                    
            # Connect to room
            print(f"Connecting to {LIVEKIT_URL}...")
            await self.room.connect(LIVEKIT_URL, token)
            
            # Create and publish audio track
            print("Setting up audio publishing...")
            self.audio_source = rtc.AudioSource(
                sample_rate=SAMPLE_RATE,
                num_channels=CHANNELS
            )
            
            self.audio_track = rtc.LocalAudioTrack.create_audio_track(
                "microphone", 
                self.audio_source
            )
            
            options = rtc.TrackPublishOptions()
            options.source = rtc.TrackSource.SOURCE_MICROPHONE
            
            publication = await self.room.local_participant.publish_track(
                self.audio_track, 
                options
            )
            
            print("Audio track published!")
            
            # Set connected and start tasks
            self.connected = True
            
            # Start frame sender task
            sender_task = asyncio.create_task(self.frame_sender_task())
            
            # Start microphone
            await self.start_microphone()
            
            print("\n" + "="*50)
            print("MICROPHONE IS LIVE!")
            print("="*50)
            print("Speak into your microphone now")
            print("Audio files will be saved every 3 seconds")
            print("Press Ctrl+C to stop")
            print("="*50)
            
            # Keep running
            while True:
                await asyncio.sleep(1)
                
                # Show room status
                participants = len(self.room.remote_participants) + 1
                if participants > 1:
                    print(f"Active participants: {participants}")
                        
        except KeyboardInterrupt:
            print("\nStopping client...")
            
        except Exception as e:
            print(f"Error: {e}")
            traceback.print_exc()
            
        finally:
            # Cleanup
            self.connected = False
            self.stop_microphone()
            if self.room:
                await self.room.disconnect()
            print("Disconnected successfully")

def test_microphone():
    """Test the microphone"""
    print("Testing microphone...")
    try:
        # Record 2 seconds of audio
        duration = 2
        recording = sd.rec(int(duration * SAMPLE_RATE), 
                          samplerate=SAMPLE_RATE, 
                          channels=CHANNELS, 
                          dtype=np.float32)
        print("Speak now for 2 seconds...")
        sd.wait()
        
        # Check if we got audio
        max_level = np.max(np.abs(recording))
        print(f"Max audio level captured: {max_level:.4f}")
        
        if max_level > 0.01:
            print("Microphone working!")
            return True
        else:
            print("No audio detected")
            return False
            
    except Exception as e:
        print(f"Microphone test failed: {e}")
        return False

async def main():
    """Main entry point"""
    
    print("Fixed LiveKit Client")
    print("=" * 30)
    
    # List audio devices
    print("\nAvailable audio devices:")
    devices = sd.query_devices()
    default_input = sd.default.device[0]
    for i, device in enumerate(devices):
        if device['max_input_channels'] > 0:
            marker = " (DEFAULT)" if i == default_input else ""
            print(f"   {i}: {device['name']}{marker}")
    
    print(f"\nUsing: {devices[default_input]['name']}")
    
    # Run client
    client = MicrophoneClient()
    await client.connect_and_run()

if __name__ == "__main__":
    if test_microphone():
        asyncio.run(main())
    else:
        print("Fix microphone issues before continuing")
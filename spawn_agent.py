#!/usr/bin/env python3
"""
File-Based Voice AI Agent - Monitors audio files and processes with Whisper
Uses your working AudioBufferProcessor base but adds file monitoring
"""

import asyncio
import time
import uuid
import os
import glob
import whisper
import numpy as np
import wave
from livekit import api
from pipecat.transports.livekit.transport import LiveKitTransport, LiveKitParams
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineTask
from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor

def generate_token(room_name, participant_name, api_key, api_secret):
    """Generate JWT token"""
    token = api.AccessToken(api_key, api_secret)
    token.with_identity(participant_name).with_name(participant_name).with_grants(
        api.VideoGrants(room_join=True, room=room_name)
    )
    return token.to_jwt()

class FileBasedVoiceProcessor(AudioBufferProcessor):
    """
    File-based voice processor that monitors audio files instead of processing corrupted LiveKit audio
    """
    def __init__(self):
        super().__init__(sample_rate=16000)
        self.frame_count = 0
        self.processed_files = set()
        self.monitoring = False
        
        print("Loading Whisper model...")
        self.whisper_model = whisper.load_model("base")
        print("Whisper model loaded")
        
        # Start file monitoring
        asyncio.create_task(self.monitor_audio_files())
        
    async def process_frame(self, frame, direction):
        """Process frames normally for StartFrame handling"""
        self.frame_count += 1
        frame_type = type(frame).__name__
        
        if hasattr(frame, 'audio') and frame.audio:
            print(f"Audio Frame #{self.frame_count}: {len(frame.audio)} bytes (ignoring - using files instead)")
        else:
            print(f"Frame #{self.frame_count}: {frame_type}")
        
        # Let AudioBufferProcessor handle the frame properly
        await super().process_frame(frame, direction)
    
    async def monitor_audio_files(self):
        """Monitor for new audio input files from client"""
        print("Starting audio file monitoring...")
        self.monitoring = True
        
        while self.monitoring:
            try:
                # Look for new audio files
                audio_files = glob.glob("audio_input_*.wav")
                
                for audio_file in audio_files:
                    if audio_file not in self.processed_files:
                        await self.process_audio_file(audio_file)
                        self.processed_files.add(audio_file)
                        
                        # Clean up file
                        try:
                            os.remove(audio_file)
                        except:
                            pass
                
                await asyncio.sleep(0.1)  # Check every 100ms
                
            except Exception as e:
                print(f"File monitoring error: {e}")
                await asyncio.sleep(1)
    
    async def process_audio_file(self, filename):
        """Process audio file with Whisper STT"""
        start_time = time.time()
        
        try:
            print(f"Processing: {filename}")
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                filename,
                language="en",
                no_speech_threshold=0.3,
                condition_on_previous_text=False
            )
            
            transcribed_text = result["text"].strip()
            processing_time = (time.time() - start_time) * 1000
            
            if transcribed_text and len(transcribed_text) > 2:
                # Generate echo response
                response_text = f"{transcribed_text}... got it"
                
                print(f"Transcription: '{transcribed_text}'")
                print(f"Response: '{response_text}'")
                print(f"Latency: {processing_time:.0f}ms")
                
                # Check sub-600ms requirement
                if processing_time < 600:
                    print("SUB-600MS LATENCY ACHIEVED!")
                else:
                    print("Latency over 600ms")
                
            else:
                print(f"No speech detected in {filename} ({processing_time:.0f}ms)")
                
        except Exception as e:
            print(f"Error processing {filename}: {e}")

async def main():
    """Main function"""
    print("File-Based Voice AI Agent")
    print("=" * 40)
    
    room_name = "voice-demo-room"
    participant_name = f"file-agent-{int(time.time())}-{str(uuid.uuid4())[:8]}"
    
    print(f"Agent: {participant_name}")
    
    token = generate_token(room_name, participant_name, "devkey", "secret")
    
    transport = LiveKitTransport(
        url="ws://localhost:7880",
        token=token,
        room_name=room_name,
        params=LiveKitParams(audio_in_enabled=True, audio_out_enabled=False)
    )
    
    voice_processor = FileBasedVoiceProcessor()
    pipeline = Pipeline([transport.input(), voice_processor])
    
    task = PipelineTask(pipeline)
    runner = PipelineRunner()
    
    print("Agent ready. Start python_client.py and speak...")
    
    try:
        await runner.run(task)
    except KeyboardInterrupt:
        print("Stopping agent...")
        voice_processor.monitoring = False
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        voice_processor.monitoring = False

if __name__ == "__main__":
    asyncio.run(main())
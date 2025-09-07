#!/usr/bin/env python3
"""
File-Based Voice AI Agent with Barge-in Support
"""

import asyncio
import time
import uuid
import os
import glob
import traceback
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
    File-based voice processor with barge-in support
    """
    def __init__(self):
        super().__init__(sample_rate=16000)
        self.frame_count = 0
        self.processed_files = set()
        self.monitoring = False
        self.current_processing = None  # Track current processing task
        self.last_file_time = 0
        
        print("Loading Whisper model...")
        self.whisper_model = whisper.load_model("tiny")
        print("Whisper model loaded")
        
    async def start_monitoring(self):
        """Start file monitoring after initialization"""
        await asyncio.sleep(0.2)  # Ensure full initialization
        await self.monitor_audio_files()
        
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
        """Monitor for new audio input files with barge-in detection"""
        print("Starting audio file monitoring with barge-in support...")
        self.monitoring = True
        
        while self.monitoring:
            try:
                # Look for new audio files
                audio_files = sorted(glob.glob("audio_input_*.wav"), key=os.path.getctime)
                
                for audio_file in audio_files:
                    if audio_file not in self.processed_files:
                        file_time = os.path.getctime(audio_file)
                        
                        # Check for barge-in (new file while processing)
                        # Uncomment these lines to test how the agent handles the barge-in.
                        """
                        if self.current_processing and not self.current_processing.done():
                            time_diff = file_time - self.last_file_time
                            if time_diff < 2.0:  # New speech within 2 seconds
                                print("BARGE-IN DETECTED! User interrupted - canceling current processing")
                                self.current_processing.cancel()
                                try:
                                    await self.current_processing
                                except asyncio.CancelledError:
                                    print("Previous processing cancelled successfully")
                        """
                        
                        # Process the new file
                        self.current_processing = asyncio.create_task(
                            self.process_audio_file_with_bargein(audio_file)
                        )
                        self.processed_files.add(audio_file)
                        self.last_file_time = file_time
                        
                        # Clean up file
                        #try:
                        #   os.remove(audio_file)
                        #except:
                        #    pass
                
                await asyncio.sleep(0.1)  # Check every 100ms
                
            except Exception as e:
                print(f"File monitoring error: {e}")
                await asyncio.sleep(1)
    
    async def process_audio_file_with_bargein(self, filename):
        """Process audio file with barge-in cancellation support"""
        start_time = time.time()
        
        try:
            # Wait briefly to ensure file is fully written
            await asyncio.sleep(0.2)
            
            # Check if file still exists before processing
            if not os.path.exists(filename):
                print(f"File {filename} no longer exists, skipping")
                return
                
            print(f"Processing: {filename}")
            
            # Check for cancellation before Whisper processing
            await asyncio.sleep(0)  # Allow cancellation
            
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                filename,
                language="en",
                no_speech_threshold=0.3,
                condition_on_previous_text=False
            )
            
            # Check for cancellation after Whisper
            await asyncio.sleep(0)
            
            transcribed_text = result["text"].strip()
            processing_time = (time.time() - start_time) * 1000
            print("=== LATENCY LOG ===")
            print(f"Timestamp: {time.strftime('%H:%M:%S.%f')[:-3]}")
            print(f"File: {filename}")
            print(f"Total Processing Time: {processing_time:.0f}ms")
            log_entry = f"LATENCY LOG: {time.strftime('%H:%M:%S')} | {filename} | {processing_time:.0f}ms | {'PASS' if processing_time < 600 else 'FAIL'}"
            print(f"Log entry is {log_entry}")
            with open("latency_log.txt", "a") as f:
                f.write(log_entry + "\n")
            print(f"Status: {'✅ SUB-600MS ACHIEVED' if processing_time < 600 else '❌ OVER 600MS'}")
            print("==================")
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
                
                # Simulate TTS response (would be interrupted by barge-in)
                print("Playing TTS response... (can be interrupted)")
                await asyncio.sleep(2)  # Simulate 2-second TTS playback
                print("TTS response completed")
                
            else:
                print(f"No speech detected in {filename} ({processing_time:.0f}ms)")
                
        except asyncio.CancelledError:
            print(f"Processing of {filename} was interrupted by user (barge-in)")
            raise
        except Exception as e:
            print(f"Error processing {filename}: {e}")
        finally:
            # Clean up file after processing (or cancellation)
            try:
                if os.path.exists(filename):
                    os.remove(filename)
                    print(f"Cleaned up: {filename}")
            except Exception as e:
                pass

async def main():
    """Main function"""
    print("File-Based Voice AI Agent with Barge-in")
    print("=" * 45)
    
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
    
    # Start monitoring after pipeline is set up
    asyncio.create_task(voice_processor.start_monitoring())
    
    try:
        await runner.run(task)
    except KeyboardInterrupt:
        print("Stopping agent...")
        voice_processor.monitoring = False
    except Exception as e:
        print(f"Error: {e}")
        traceback.print_exc()
    finally:
        voice_processor.monitoring = False

if __name__ == "__main__":
    asyncio.run(main())
import sounddevice as sd
import numpy as np
import time

# Generate a simple beep
duration = 1  # seconds
sample_rate = 48000
frequency = 440  # A4 note

t = np.linspace(0, duration, int(sample_rate * duration))
beep = 0.3 * np.sin(2 * np.pi * frequency * t)

print("Playing test beep...")
sd.play(beep, samplerate=sample_rate)
sd.wait()  # Wait until sound finishes
print("Test beep finished")

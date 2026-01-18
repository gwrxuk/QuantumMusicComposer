import numpy as np
import librosa
import discopy
from discopy.quantum import Circuit, Id, Rx, Ry, Rz, CX, H, Measure
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
import music21
from pydub import AudioSegment
from pydub.generators import Sine
import os
import scipy.ndimage
import argparse
import sys

# Configuration
INPUT_AUDIO = 'music/Mon morceau.m4a'
QUBITS = 8
STEPS_PER_SECOND = 1  # 1 step per second = long sustained notes (1 second each)
DURATION_SECONDS = 120  # 2 minutes
TOTAL_STEPS = DURATION_SECONDS * STEPS_PER_SECOND

# Unique scaling factors for each qubit to ensure distinct rotation angles
# even if input features are similar.
QUBIT_SCALES = [0.8, 1.2, 0.9, 1.4, 0.6, 1.1, 1.3, 0.7]

def load_and_process_audio(file_path, n_steps, n_features):
    print(f"Loading {file_path}...")
    try:
        y, sr = librosa.load(file_path, sr=None)
    except Exception as e:
        print(f"Error loading audio with librosa: {e}")
        # Create dummy data if file load fails (fallback)
        print("Using dummy noise data.")
        y = np.random.uniform(-1, 1, 44100 * 10)
        sr = 44100

    # Extract MFCCs
    # We want exactly n_steps columns.
    # Calculate hop_length to approximate this, then interpolate
    hop_length = len(y) // n_steps
    if hop_length < 1: hop_length = 1
    
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_features, hop_length=hop_length)
    
    # Interpolate to exactly n_steps
    # mfcc shape: (n_features, time_steps)
    current_steps = mfcc.shape[1]
    zoom_factor = n_steps / current_steps
    
    # Zoom along time axis (axis 1)
    mfcc_resampled = scipy.ndimage.zoom(mfcc, (1, zoom_factor), order=1)
    
    # Trim or pad if slightly off due to rounding
    if mfcc_resampled.shape[1] > n_steps:
        mfcc_resampled = mfcc_resampled[:, :n_steps]
    elif mfcc_resampled.shape[1] < n_steps:
        padding = np.zeros((n_features, n_steps - mfcc_resampled.shape[1]))
        mfcc_resampled = np.hstack((mfcc_resampled, padding))
        
    # Normalize to [0, 2*pi] for rotation parameters
    min_val = mfcc_resampled.min()
    max_val = mfcc_resampled.max()
    if max_val - min_val > 1e-6:
        mfcc_norm = (mfcc_resampled - min_val) / (max_val - min_val) * 2 * np.pi
    else:
        mfcc_norm = np.zeros_like(mfcc_resampled)
        
    return mfcc_norm.T # Shape (n_steps, n_features)

def create_discocat_diagram(params, rotation_scale=1.0):
    """
    Creates a DisCoCat string diagram (quantum circuit) parameterized by audio features.
    """
    # Initialize identity on n qubits
    circuit = Id(QUBITS)
    
    # 1. Superposition
    for i in range(QUBITS):
        circuit = circuit >> (Id(i) @ H @ Id(QUBITS - 1 - i))
        
    # 2. Audio Injection (Phase Rotations)
    for i in range(QUBITS):
        # Param is float
        # Apply per-qubit scale
        angle = float(params[i]) * rotation_scale * QUBIT_SCALES[i]
        circuit = circuit >> (Id(i) @ Rz(angle) @ Id(QUBITS - 1 - i))
        
    # 3. Entanglement (Linear Chain)
    for i in range(QUBITS - 1):
        circuit = circuit >> (Id(i) @ CX @ Id(QUBITS - 2 - i))
        
    # 4. More Audio Injection (X Rotations) - Shift params to diversify
    for i in range(QUBITS):
        param_idx = (i + 1) % QUBITS
        angle = float(params[param_idx]) * rotation_scale * QUBIT_SCALES[i]
        circuit = circuit >> (Id(i) @ Rx(angle) @ Id(QUBITS - 1 - i))

    # 5. Even More Rotation (Y Rotations) - Shift params further
    for i in range(QUBITS):
        param_idx = (i + 2) % QUBITS
        angle = float(params[param_idx]) * rotation_scale * QUBIT_SCALES[i]
        circuit = circuit >> (Id(i) @ Ry(angle) @ Id(QUBITS - 1 - i))
        
    return circuit

def diagram_to_qiskit(diagram, params, rotation_scale=1.0):
    """
    Converts the DisCoCat diagram to a Qiskit circuit.
    Since discopy export can be version-dependent, we implement a robust builder.
    """
    try:
        # Try native conversion
        return diagram.to_qiskit()
    except (AttributeError, ImportError, Exception) as e:
        # Fallback: Manual construction mimicking the diagram structure
        qc = QuantumCircuit(QUBITS)
        
        # H layer
        qc.h(range(QUBITS))
        
        # Rz layer
        for i in range(QUBITS):
            angle = float(params[i]) * rotation_scale * QUBIT_SCALES[i]
            qc.rz(angle, i)
            
        # CX layer
        for i in range(QUBITS - 1):
            qc.cx(i, i+1)
            
        # Rx layer
        for i in range(QUBITS):
            param_idx = (i + 1) % QUBITS
            angle = float(params[param_idx]) * rotation_scale * QUBIT_SCALES[i]
            qc.rx(angle, i)

        # Ry layer (Extra rotation)
        for i in range(QUBITS):
            param_idx = (i + 2) % QUBITS
            angle = float(params[param_idx]) * rotation_scale * QUBIT_SCALES[i]
            qc.ry(angle, i)
            
        qc.measure_all()
        return qc

def generate_music(input_audio, output_dir, shots, rotation_scale):
    os.makedirs(output_dir, exist_ok=True)
    output_score = os.path.join(output_dir, 'quantum_score.musicxml')
    output_mp3 = os.path.join(output_dir, 'quantum_music.mp3')

    print(f"Step 1: Reading audio and converting to tensor... (Scale: {rotation_scale})")
    features = load_and_process_audio(input_audio, TOTAL_STEPS, QUBITS)
    
    print(f"Step 2 & 3: Creating DisCoCat diagrams and running simulation... (Shots: {shots})")
    sim = AerSimulator()
    notes_sequence = []
    
    # Scale mapping (C Major scale for 8 qubits - one full octave)
    # 0: C4, 1: D4, 2: E4, 3: F4, 4: G4, 5: A4, 6: B4, 7: C5
    scale_notes = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5']
    
    for i, params in enumerate(features):
        if i % 100 == 0:
            print(f"Processing step {i}/{TOTAL_STEPS}...")
            
        # Create diagram
        diagram = create_discocat_diagram(params, rotation_scale)
        
        # Convert to Qiskit
        qc = diagram_to_qiskit(diagram, params, rotation_scale)
        
        # Run simulation (Collapse)
        result = sim.run(qc, shots=shots).result()
        counts = result.get_counts()
        # Select most probable state
        collapsed_state = max(counts, key=counts.get)
        
        notes_sequence.append(collapsed_state)
        
    print("Step 4 & 5: Creating music score and MP3...")
    
    score = music21.stream.Score()
    # Add metadata
    score.insert(0, music21.metadata.Metadata())
    score.metadata.title = f"Quantum Collapse in C Major (Shots={shots}, Scale={rotation_scale})"
    score.metadata.composer = "Qiskit & DisCoCat"
    
    part = music21.stream.Part()
    score.append(part)
    
    # Audio synthesis
    full_audio = AudioSegment.silent(duration=0)
    step_duration_ms = int(1000 / STEPS_PER_SECOND)
    
    for state_str in notes_sequence:
        # Revert string to map to list index correctly (Qiskit bit 0 is rightmost)
        bits = state_str[::-1]
        
        active_notes = []
        for idx, bit in enumerate(bits):
            if idx < len(scale_notes) and bit == '1':
                active_notes.append(scale_notes[idx])
        
        # Score generation
        if active_notes:
            chord = music21.chord.Chord(active_notes)
            chord.quarterLength = 1.0 # 1 beat
            part.append(chord)
        else:
            rest = music21.note.Rest()
            rest.quarterLength = 1.0
            part.append(rest)
            
        # MP3 Synthesis
        step_audio = AudioSegment.silent(duration=step_duration_ms)
        if active_notes:
            for note_name in active_notes:
                p = music21.pitch.Pitch(note_name)
                freq = p.frequency
                # Generate sine wave
                wave = Sine(freq).to_audio_segment(duration=step_duration_ms).apply_gain(-12)
                # Smooth envelope for sustained notes
                fade_time = min(100, step_duration_ms // 4)  # Up to 100ms fade for longer notes
                wave = wave.fade_in(fade_time).fade_out(fade_time)
                step_audio = step_audio.overlay(wave)
        
        full_audio += step_audio
        
    # Export Score
    try:
        score.write('musicxml', fp=output_score)
        print(f"Score saved to {output_score}")
    except Exception as e:
        print(f"Error saving score: {e}")
        
    # Export MP3
    try:
        full_audio.export(output_mp3, format="mp3")
        print(f"MP3 saved to {output_mp3}")
    except Exception as e:
        print(f"Error saving MP3: {e}")
        print("Trying wav format...")
        full_audio.export(output_mp3.replace('.mp3', '.wav'), format="wav")

def main():
    parser = argparse.ArgumentParser(description='Quantum Music Composer')
    parser.add_argument('--output', type=str, default='.', help='Output directory')
    parser.add_argument('--shots', type=int, default=100, help='Number of shots for measurement')
    parser.add_argument('--scale', type=float, default=1.0, help='Rotation scaling factor')
    
    args = parser.parse_args()
    
    generate_music(INPUT_AUDIO, args.output, args.shots, args.scale)

if __name__ == "__main__":
    main()

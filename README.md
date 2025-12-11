# Quantum Music Composer

This project generates a unique musical composition by processing an input audio file through a quantum computing simulation. It uses the principles of **Categorical Quantum Mechanics (via DisCoCat)** to map audio features onto quantum circuits, simulates the quantum state collapse, and translates the results into a new musical score and MP3.

## Flow of the Application

The `quantum_music.py` script follows a 5-step pipeline:

### 1. Audio Ingestion & Feature Extraction
*   **Input**: `music/Mon morceau.m4a`
*   **Process**: 
    *   The audio is loaded using `librosa`.
    *   It extracts **MFCCs (Mel-frequency cepstral coefficients)** to get the timbral features of the sound.
    *   These features are resized to exactly 8 dimensions (matching the 8 qubits) and 480 time steps (for a 2-minute duration at 4 beats/sec).
    *   The values are normalized to the range $[0, 2\pi]$ to serve as rotation angles for quantum gates.

### 2. DisCoCat String Diagrams
*   **Process**: For each time step, a "string diagram" is constructed using `discopy`.
*   **Theory**: This represents a process in a symmetric monoidal category.
    *   **State Preparation**: Qubits start in superposition ($H$ gates).
    *   **Information Injection**: Audio features drive Z-rotations ($R_z$).
    *   **Entanglement**: A layer of CNOT gates entangles the qubits, creating quantum correlations between the different features.
    *   **Modulation**: A second layer of features drives X-rotations ($R_x$).
    *   **Extra Rotation**: A third layer of features drives Y-rotations ($R_y$) for added complexity.

### 3. Quantum Simulation (Qiskit)
*   **Conversion**: The abstract string diagram is converted into a concrete `qiskit.QuantumCircuit`.
*   **Simulation**: The circuit is run on the `AerSimulator` (local quantum simulator).
*   **Collapse**: The wavefunction is measured 100 times per step. The most frequent resulting bitstring (e.g., `10100110`) is selected as the collapsed state.

### 4. Sonification (Mapping to Music)
*   **Mapping**: The 8-bit measurement result is mapped to a musical scale (C Major Pentatonic + extensions).
    *   Each bit corresponds to a specific pitch (e.g., Bit 0 $\rightarrow$ C4, Bit 1 $\rightarrow$ D4, etc.).
    *   If a bit is `1`, that note is played; if `0`, it is silent.
*   **Harmony**: This allows for chords (polyphony) or silence (rests) depending on the quantum interference patterns.

### 5. Output Generation
*   **MusicXML**: A sheet music file (`quantum_score.musicxml`) is generated using `music21`.
*   **MP3**: An audio file (`quantum_music.mp3`) is synthesized using `pydub`, creating sine waves for the active notes.

## Requirements

*   Python 3.10+
*   Dependencies (see `requirements.txt`):
    *   `qiskit`, `qiskit-aer`
    *   `discopy`, `lambeq`
    *   `librosa`
    *   `music21`
    *   `pydub`
    *   `ffmpeg` (system dependency for audio processing)

## Usage

Run the script directly:

```bash
python3 quantum_music.py
```

The output files `quantum_music.mp3` and `quantum_score.musicxml` will be created in the project root.


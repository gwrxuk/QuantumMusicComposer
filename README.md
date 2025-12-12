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
    *   **Decorrelation**: Each qubit has a unique scaling factor applied to its rotation angle, ensuring distinct behavior across the 8 voices even if input features are similar.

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

## Variations

This project includes multiple variations of the generated music, demonstrating how quantum parameters affect the composition. You can generate your own using command-line arguments.

### Generating Variations

```bash
# Basic usage
python3 quantum_music.py --output output/my_variation

# Control "Chaos" (Rotation Scale) and "Probabilistic Stability" (Shots)
python3 quantum_music.py --output output/high_chaos --scale 2.0 --shots 10
```

*   `--shots`: Number of simulation runs per time step. 
    *   **Low (10)**: More random/chaotic results.
    *   **High (1000)**: More stable, statistically likely results.
*   `--scale`: Multiplier for the rotation angles extracted from audio.
    *   **< 1.0**: Subtle variations, closer to initial state.
    *   **> 1.0**: Extreme rotations, more complex interference patterns.

### Pre-generated Examples

The `output/` folder contains 10 distinct versions.

#### Standard Variations (v1-v5)
1.  **`output/v1`** (`--shots 10`, `--scale 1.0`): **Low Shots**. Highly probabilistic and jittery.
2.  **`output/v2`** (`--shots 1000`, `--scale 1.0`): **High Shots**. The "averaged" quantum response, more stable.
3.  **`output/v3`** (`--shots 100`, `--scale 0.5`): **Low Rotation**. Muted quantum effects, sparser or more predictable.
4.  **`output/v4`** (`--shots 100`, `--scale 2.0`): **High Rotation**. Chaotic, dense interference patterns.
5.  **`output/v5`** (`--shots 50`, `--scale 1.5`): **Balanced**. A middle ground between randomness and structure.

#### High Precision & Decorrelated Variations (v6-v10)
These versions use **unique rotation angles per qubit** and very high shot counts (>10,000) to ensure the most statistically significant "quantum collapse" result is chosen.

6.  **`output/v6`** (`--shots 10000`, `--scale 1.0`): **High Precision Standard**. Deeply convergent result.
7.  **`output/v7`** (`--shots 15000`, `--scale 1.5`): **High Precision + Active**. More movement, strictly converged.
8.  **`output/v8`** (`--shots 20000`, `--scale 2.0`): **Maximum Precision + Chaos**. Complex interference resolved with high certainty.
9.  **`output/v9`** (`--shots 10000`, `--scale 0.8`): **High Precision + Subtle**. Delicate quantum textures.
10. **`output/v10`** (`--shots 12000`, `--scale 1.2`): **High Precision + Slightly Enhanced**. A rich, well-defined composition.



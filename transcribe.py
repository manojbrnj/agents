from pathlib import Path
from faster_whisper import WhisperModel

audio_folder = Path(
    r"E:\AI SECURITY\Udemy - The Complete LangChain, LangGraph, & LangSmith Course (2026) 2026-2\9 - LangGraph Persistence and Memory"
)

output_folder = audio_folder / "transcripts"
output_folder.mkdir(exist_ok=True)

model = WhisperModel("small", device="cpu", compute_type="int8")

wav_files = sorted(audio_folder.glob("*.wav"))

print(f"Total WAV files: {len(wav_files)}")

for audio_file in wav_files:
    print(f"Transcribing: {audio_file.name}")

    segments, info = model.transcribe(
        str(audio_file),
        language="en",
        beam_size=5,
        vad_filter=True
    )

    output_file = output_folder / f"{audio_file.stem}.txt"

    with open(output_file, "w", encoding="utf-8") as file:
        for segment in segments:
            file.write(segment.text.strip() + "\n")

    print(f"Completed: {output_file.name}")

print("All transcription completed!")
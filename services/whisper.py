import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["CT2_USE_MKL"] = "0"

import threading
import eng_to_ipa as ipa

from faster_whisper import WhisperModel

model = WhisperModel(
    "small.en",
    device="cpu",
    compute_type="float32",
    cpu_threads=1,
    num_workers=1
)

model_lock = threading.Lock()


# Chuyển text sang IPA
def get_ipa(text: str):
    try:
        return ipa.convert(text)
    except Exception as e:
        print("IPA error:", e)
        return None


def transcribe_audio(audio_path: str):

    sentences = []

    with model_lock:

        segments, info = model.transcribe(
            audio_path,
            language="en",
            beam_size=1,
            word_timestamps=True,
            vad_filter=False,
            condition_on_previous_text=False
        )

        for index, segment in enumerate(segments):

            text = segment.text.strip()

            words = [
                {
                    "text": word.word.strip(),
                    "start_ms": round(word.start * 1000),
                    "end_ms": round(word.end * 1000),
                    "score": word.probability
                }
                for word in (segment.words or [])
            ]

            sentences.append({
                "id": index + 1,
                "order": index + 1,
                "text": text,
                "start_ms": round(segment.start * 1000),
                "end_ms": round(segment.end * 1000),
                "words": words
            })

    # Generate IPA
    for sentence in sentences:

        sentence["ipa"] = get_ipa(sentence["text"])

        print(
            f"Processing {sentence['order']}/{len(sentences)}",
            flush=True
        )

    return sentences
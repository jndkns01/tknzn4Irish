"""Optional English-word filtering for corpus cleaning, using Facebook's
fastText language-identification model. Only imported when
``--filter-english`` is passed, so users who don't need it don't need the
``fasttext``/``huggingface_hub`` dependencies installed.
"""

from __future__ import annotations


def find_english_words(tokens: list[str], k: int = 5, progress_every: int = 50_000) -> list[str]:
    """Return the distinct words in ``tokens`` that fastText identifies as English
    (and not also plausibly Irish).

    The model is run once per distinct word, not once per token: a word gets the
    same prediction wherever it occurs, so the result is the same but far
    faster on a corpus with many repeats.
    """
    import fasttext
    from huggingface_hub import hf_hub_download

    model_path = hf_hub_download(
        repo_id="facebook/fasttext-language-identification", filename="model.bin"
    )
    model = fasttext.load_model(model_path)

    distinct = sorted(set(tokens))
    english_words = []
    for i, word in enumerate(distinct, 1):
        labels = model.predict(word.lower(), k=k)[0]
        if "__label__eng_Latn" in labels and "__label__gle_Latn" not in labels:
            english_words.append(word)
        if progress_every and i % progress_every == 0:
            print(f"  fastText: checked {i} of {len(distinct)} distinct words", flush=True)
    return english_words

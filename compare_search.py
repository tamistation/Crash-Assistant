from pathlib import Path

import numpy as np
from fastembed import TextEmbedding
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from find_similar import keep_crash_lines, load_reports, make_vectorizer

VECTORS_FILE = Path("data/embeddings.npy")


def get_embeddings(texts):
    """Turn every text into 384 numbers. Save them, because this is slow."""
    if VECTORS_FILE.exists():
        saved = np.load(VECTORS_FILE)
        if len(saved) == len(texts):
            return saved

    model = TextEmbedding("BAAI/bge-small-en-v1.5")
    vectors = []
    for vector in model.embed(texts, batch_size=16):
        vectors.append(vector)
        if len(vectors) % 100 == 0:
            print(f"   {len(vectors)} of {len(texts)} done")
    vectors = np.array(vectors)
    np.save(VECTORS_FILE, vectors)
    return vectors


def to_ranks(scores):
    """For each crash, give every report its place: 0 is the best match."""
    return (-scores).argsort(axis=1).argsort(axis=1)


def hit_rate(scores, causes, top=5):
    """How often do the top results include a crash with the same root cause?"""
    counts = causes.value_counts()
    hits = total = 0
    for i, cause in causes.dropna().items():
        if counts[cause] < 2:
            continue  # no other crash has this cause, so it can't be found
        best = (-scores[i]).argsort()[:top]
        hits += (causes.iloc[best] == cause).any()
        total += 1
    return hits, total


reports = load_reports().sort_values("Url").reset_index(drop=True)
texts = (reports["Title"] + "\n" + reports["Body"]).tolist()

print("Word search...")
vectorizer = TfidfVectorizer(
    stop_words="english", token_pattern=r"[A-Za-z]{3,}", sublinear_tf=True
)
word_scores = cosine_similarity(vectorizer.fit_transform(texts))

print("Meaning search, this can take several minutes the first time...")
meaning_scores = cosine_similarity(get_embeddings(texts))

# A crash must not find itself
np.fill_diagonal(word_scores, -1)
np.fill_diagonal(meaning_scores, -1)

# Hybrid: reward reports that rank high in both searches
hybrid_scores = 1 / (60 + to_ranks(word_scores)) + 1 / (60 + to_ranks(meaning_scores))
np.fill_diagonal(hybrid_scores, -1)

print("\nSame root cause in the top 5:")
for name, scores in [
    ("Words", word_scores),
    ("Meaning", meaning_scores),
    ("Hybrid", hybrid_scores),
]:
    hits, total = hit_rate(scores, reports["RootCause"])
    print(f"   {name:8} {hits} of {total}  ({hits / total:.0%})")

    # Words again, but only on the lines that describe the crash
clean = [keep_crash_lines(t, b) for t, b in zip(reports["Title"], reports["Body"])]
clean_scores = cosine_similarity(make_vectorizer().fit_transform(clean))
np.fill_diagonal(clean_scores, -1)
hits, total = hit_rate(clean_scores, reports["RootCause"])
print(f"   {'Clean':8} {hits} of {total}  ({hits / total:.0%})")
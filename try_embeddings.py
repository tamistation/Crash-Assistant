from fastembed import TextEmbedding
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

question = "The app closes by itself"
sentences = [
    "The application crashes suddenly",   # same meaning, different words
    "Change the colour of the app icon",  # different meaning, shares "app"
]

# 1. Word search: what we use now
vectorizer = TfidfVectorizer(stop_words="english")
words = vectorizer.fit_transform([question] + sentences)
word_scores = cosine_similarity(words[0], words[1:])[0]

# 2. Meaning search: embeddings
model = TextEmbedding("BAAI/bge-small-en-v1.5")  # downloads once
vectors = list(model.embed([question] + sentences))
meaning_scores = cosine_similarity([vectors[0]], vectors[1:])[0]

print("Numbers per sentence:", len(vectors[0]))
print("\nQuestion:", question)
for i, sentence in enumerate(sentences):
    print(f"\n{sentence}")
    print(f"   word score:    {word_scores[i]:.2f}")
    print(f"   meaning score: {meaning_scores[i]:.2f}")
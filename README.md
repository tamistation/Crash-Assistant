# Crash Assistant

Paste an Android crash log. Crash Assistant finds similar crashes in 1,190 real bug reports and explains the likely cause.

**[Try it live](https://android-crash-assistant.streamlit.app/)**

## How it works

1. **Find the root cause.** Python reads the log and picks the exception behind the crash.
2. **Search.** TF-IDF and cosine similarity find the 5 most similar past reports.
3. **Explain.** Gemini reads the crash and those 5 reports, then gives the cause, the location, a fix and its confidence.

This is retrieval-augmented generation (RAG): the AI answers using real reports, not only what it learned in training.

## Results

**Search:** how often the top 5 includes a crash with the same root cause, on 896 crashes.

| Method | Hit rate |
|---|---|
| Embeddings (bge-small) | 69% |
| TF-IDF | 71% |
| Hybrid | 71% |
| **TF-IDF on cleaned crash logs** | **81%** |

Embeddings didn't beat keyword search here. Cleaning the text helped most.

**Answers:** a first test on 10 real crashes, with each crash hidden from the search.

- Named the right class and line: 9 of 10
- Invented a report: 0 of 10
- Wrongly rejected a real crash: 0 of 10

Testing also found two problems, both fixed by changing the prompt: the AI treated a handled error as a crash, and it once suggested deleting a database without warning that users could lose data.

## Limits

- The answer test is small, and the AI tends to be too confident.
- The reports rarely include the final fix, so suggested fixes come mostly from the AI's general knowledge.
- Always check a suggested fix before using it.

## Data

Public GitHub issues from AnkiDroid, Signal, WordPress, Thunderbird, AntennaPod and NewPipe. They are stored in SQL Server, with email addresses and phone numbers hidden in the online copy.

## Built with

Python, SQL Server, pandas, scikit-learn, Gemini API, Streamlit and Power BI

## Run it yourself

Create a `.env` file containing `GEMINI_API_KEY=your-key`, then run:

```
pip install -r requirements.txt
streamlit run app.py
```


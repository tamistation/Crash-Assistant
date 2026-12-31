from dotenv import load_dotenv
from google import genai

MODEL = "gemini-3.5-flash"

load_dotenv()            # reads your key from the .env file
client = genai.Client()  # finds GEMINI_API_KEY by itself

response = client.models.generate_content(
    model=MODEL,
    contents="In one sentence, what is a NullPointerException in Android?",
)
print(response.text)
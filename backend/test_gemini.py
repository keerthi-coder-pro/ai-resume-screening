from google import genai

client = genai.Client(api_key="AIzaSyDW4e8AOJCWwo1KUB945b0G_P2FVXkgt38")

res = client.models.generate_content(
    model="gemini-2.0-flash",
    contents="Say hello in one sentence"
)

print(res.text)
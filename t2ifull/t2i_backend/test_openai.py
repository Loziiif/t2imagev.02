import os
from dotenv import load_dotenv
from openai import OpenAI

# .env-г тодорхой замаар уншуулна
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

print("API KEY:", api_key)  # debug

client = OpenAI(api_key=api_key)

res = client.responses.create(
    model="gpt-4.1-mini",
    input="Translate to English: уулан дээр зогсож байгаа гэр бүл"
)

print("RESULT:", res.output_text)
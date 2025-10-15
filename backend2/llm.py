import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

g_client = genai.Client(api_key=os.getenv("GEMINI_KEY", "").strip())

GEMINI_25_FLASH         = 'gemini-2.5-flash'
GEMINI_25_FLASH_LITE    = 'gemini-2.5-flash-lite'
GEMINI_20_FLASH         = 'gemini-2.0-flash'
GEMINI_20_FLASH_LITE    = 'gemini-2.0-flash-lite'


def query_gemini(text, model=GEMINI_20_FLASH):
    response = g_client.models.generate_content(model=model, contents=text)
    return response.text
    
if __name__ == '__main__':
    query = "Name 10 Indian based news websites"
    resp = query_gemini(query, GEMINI_20_FLASH_LITE) 
    print(resp)
    
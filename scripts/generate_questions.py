import openai
import json
import os
from dotenv import load_dotenv

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

def generate_and_save_bank(num_questions=50, filename="question_bank.json"):
    prompt = f"""
    You are an Excel expert. Generate {num_questions} diverse, high-quality Excel interview questions
    covering topics like formulas (VLOOKUP, INDEX/MATCH, XLOOKUP), Pivot Tables, data cleaning,
    conditional formatting, charts, and Power Query.

    For each question, also provide an ideal, concise answer with key concepts.

    Return them strictly as a JSON list of objects like:
    [
      {{
        "question": "...",
        "ideal_answer": "..."
      }}
    ]
    Make sure the JSON is valid and contains nothing else.
    """
    print(f"Generating {num_questions} questions... (This may take a moment)")
    try:

        response = openai.chat.completions.create(
            model="gpt-3.5-turbo",  # <-- Use this model instead
            messages=[{"role": "system", "content": prompt}],
            temperature=0.7,
        )

        content = response.choices[0].message.content.strip()
        json_content = json.loads(content)
        with open(filename, "w") as f:
            json.dump(json_content, f, indent=4)
        print(f"Successfully saved {len(json_content)} questions to {filename}")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    generate_and_save_bank()
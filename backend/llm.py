# backend/llm.py
from dotenv import load_dotenv
import os
import requests
from typing import Dict, Any
import traceback


load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"



def build_prompt(top_meal: Dict[str, Any], user_context: Dict[str, Any]) -> str:
    breakdown = top_meal["score_breakdown"]

    prompt = f"""You are a nutrition assistant explaining why a specific meal was recommended by a scoring algorithm. Be concise, warm, and specific. Use the exact numbers given - do not invent or estimate any nutrition figures.

User context:
- Goal: {user_context.get('goal')}
- Budget: ₹{user_context.get('budget')}
- Time available: {user_context.get('time_minutes')} minutes
- Protein still needed today: {user_context.get('protein_remaining')}g
- Ingredients already at home: {', '.join(user_context.get('available_ingredients', [])) or 'none specified'}

Recommended meal: {top_meal['name']}
- Protein: {top_meal['protein']}g
- Calories: {top_meal['calories']}
- Fat: {top_meal['fat']}g
- Carbs: {top_meal['carbs']}g
- Cost: ₹{top_meal['cost']}
- Time to cook: {top_meal['time_minutes']} minutes
- Ingredients used: {', '.join(top_meal['ingredients'])}

Score breakdown (0-100 each):
- Protein fit: {breakdown['protein_fit']}
- Cost efficiency: {breakdown['cost_efficiency']}
- Ingredient match: {breakdown['ingredient_match']}
- Time fit: {breakdown['time_fit']}
- Goal alignment: {breakdown['goal_alignment']}
- Overall score: {top_meal['score']}/100

Write a 3-4 sentence explanation of why this meal is the best choice right now for this user. Reference specific numbers naturally (protein remaining, cost, ingredients they already have). Do not use markdown formatting. Do not repeat the score breakdown as a list - weave it into natural sentences."""

    return prompt


def get_explanation(top_meal: Dict[str, Any], user_context: Dict[str, Any]) -> str:
    """
    Calls Groq (Llama 3.3 70B) to generate a natural-language explanation
    for the top-ranked meal. Falls back to a template if the API call
    fails or no key is configured, so the app never breaks mid-demo.
    """
    if not GROQ_API_KEY:
        print("[llm.py] No GROQ_API_KEY found — using fallback explanation.")
        return _fallback_explanation(top_meal, user_context)

    prompt = build_prompt(top_meal, user_context)

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.6,
        "max_tokens": 200,
    }

    try:
        response = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
    
        print(f"[llm.py] Groq call failed:")
        traceback.print_exc()
        return _fallback_explanation(top_meal, user_context)


def _fallback_explanation(top_meal: Dict[str, Any], user_context: Dict[str, Any]) -> str:
    protein_remaining = user_context.get("protein_remaining", 0)
    matched_ingredients = set(
        i.lower().strip() for i in user_context.get("available_ingredients", [])
    ).intersection(set(i.lower().strip() for i in top_meal["ingredients"]))

    parts = [
        f"{top_meal['name']} gives you {top_meal['protein']}g of protein"
    ]
    if protein_remaining > 0:
        parts.append(f"toward the {protein_remaining}g you still need today")
    parts.append(f"for ₹{top_meal['cost']}, ready in {top_meal['time_minutes']} minutes")
    if matched_ingredients:
        parts.append(f"and uses ingredients you already have ({', '.join(matched_ingredients)})")

    return ". ".join(parts).capitalize() + "."

# --- Quick self-test: run `python llm.py` directly to sanity check ---
if __name__ == "__main__":
    import json
    from scoring import rank_meals

    with open("data/meals.json") as f:
        meals = json.load(f)

    user_context = {
        "goal": "lose_fat",
        "budget": 200,
        "time_minutes": 25,
        "protein_remaining": 40,
        "available_ingredients": ["chicken", "rice", "onion"],
    }

    results = rank_meals(meals=meals, **user_context)

    if not results:
        print("No meals matched the filters.")
    else:
        top = results[0]
        explanation = get_explanation(top, user_context)
        print(f"Top pick: {top['name']} (score={top['score']})")
        print(f"Explanation: {explanation}")
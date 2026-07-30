# backend/main.py

import json
import os
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from scoring import rank_meals
from llm import get_explanation

load_dotenv()
print("GROQ KEY LOADED:", bool(os.getenv("GROQ_API_KEY")), "- starts with:", os.getenv("GROQ_API_KEY", "")[:6])

app = FastAPI(title="NutriMind API")

# --- CORS: allow the Next.js frontend to call this API ---
# During dev, Next.js runs on localhost:3000. Add your deployed
# frontend URL here too once you deploy (Vercel gives you a URL).
origins = [
    "http://localhost:3000",
    os.getenv("FRONTEND_URL", ""),  # set this in .env after deploying
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in origins if o],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Load meal data once at startup, not per-request ---
MEALS_PATH = os.path.join(os.path.dirname(__file__), "data", "meals.json")
with open(MEALS_PATH) as f:
    MEALS = json.load(f)


# --- Request/response schemas ---
class RecommendRequest(BaseModel):
    goal: str = Field(..., examples=["lose_fat"])
    budget: float = Field(..., gt=0, examples=[200])
    time_minutes: int = Field(..., gt=0, examples=[25])
    protein_remaining: float = Field(..., ge=0, examples=[40])
    available_ingredients: List[str] = Field(default_factory=list)
    vegetarian_only: bool = False
    meal_type: Optional[str] = None  # "breakfast" | "lunch" | "dinner" | "snack"


class RankedMeal(BaseModel):
    id: int
    name: str
    ingredients: List[str]
    calories: float
    protein: float
    fat: float
    carbs: float
    cost: float
    time_minutes: int
    difficulty: str
    vegetarian: bool
    score: float
    score_breakdown: dict


class RecommendResponse(BaseModel):
    ranked_meals: List[RankedMeal]
    top_pick_explanation: str


@app.get("/")
def health_check():
    return {"status": "ok", "message": "NutriMind API is running"}


@app.post("/recommend", response_model=RecommendResponse)
def recommend(request: RecommendRequest):
    results = rank_meals(
        meals=MEALS,
        goal=request.goal,
        budget=request.budget,
        time_minutes=request.time_minutes,
        protein_remaining=request.protein_remaining,
        available_ingredients=request.available_ingredients,
        vegetarian_only=request.vegetarian_only,
        meal_type=request.meal_type,
        top_n=5,
    )

    if not results:
        raise HTTPException(
            status_code=404,
            detail="No meals match your constraints. Try increasing your budget or time.",
        )

    top_meal = results[0]
    user_context = request.model_dump()
    explanation = get_explanation(top_meal, user_context)

    return RecommendResponse(
        ranked_meals=results,
        top_pick_explanation=explanation,
    )
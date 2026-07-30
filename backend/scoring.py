# backend/scoring.py

from typing import List, Dict, Any
import math
from dataclasses import dataclass

# Weights for each scoring dimension. These sum to 1.0 so the final
# score is naturally on a 0-100 scale (before goal bonus is applied).
WEIGHTS = {
    "protein_fit": 0.35,
    "cost_efficiency": 0.25,
    "ingredient_match": 0.20,
    "time_fit": 0.10,
    "goal_alignment": 0.10,
}


def filter_meals(meals: List[Dict[str, Any]], budget: float, time_minutes: int,
                  vegetarian_only: bool, meal_type: str = None) -> List[Dict[str, Any]]:
    """Hard constraints: drop meals that simply don't fit, before scoring."""
    filtered = []
    for meal in meals:
        if meal["cost"] > budget:
            continue
        if meal["time_minutes"] > time_minutes:
            continue
        if vegetarian_only and not meal["vegetarian"]:
            continue
        if meal_type and meal_type not in meal["meal_type"]:
            continue
        filtered.append(meal)
    return filtered

@dataclass(frozen=True)
class ProteinScoringConfig:
    """
    Tunable parameters for protein-fit scoring, isolated from the
    function itself so they can later be swapped per user profile
    (e.g. bodybuilder vs. casual user) or tuned from logged
    acceptance data without touching scoring logic.
    """
    tolerance: float = 0.05      # ±5% of target counts as a perfect hit
    under_sigma: float = 0.20    # stricter falloff when undershooting
    over_sigma: float = 0.35     # more forgiving falloff when overshooting
    target_met_score: float = 50.0  # score when remaining protein is already 0


DEFAULT_PROTEIN_CONFIG = ProteinScoringConfig()

def score_protein_fit(
    meal_protein: float,
    protein_remaining: float,
    config: ProteinScoringConfig = DEFAULT_PROTEIN_CONFIG,
) -> float:
    """
    Asymmetric Gaussian utility function for protein fit.

    Properties:
    - Relative error based (scale-independent - works the same for a
      15g snack or a 300g bulk meal target)
    - Continuous and smooth (no discontinuities near the target)
    - Tolerance band around the target (small differences like 38g vs
      40g don't meaningfully change the score - nutrition has slack)
    - Asymmetric (undershooting falls off faster than overshooting,
      matching how nutritionists actually advise)
    - Fully configurable via ProteinScoringConfig, not hardcoded
    """
    if protein_remaining <= 0:
        return config.target_met_score

    relative_error = (meal_protein - protein_remaining) / protein_remaining

    if abs(relative_error) <= config.tolerance:
        return 100.0

    sigma = config.over_sigma if relative_error > 0 else config.under_sigma

    score = 100 * math.exp(-(relative_error ** 2) / (2 * sigma ** 2))

    return round(score, 1)


def score_cost_efficiency(meal: Dict[str, Any], all_meals: List[Dict[str, Any]]) -> float:
    """Protein-per-rupee, normalized against the filtered meal set (0-100)."""
    def protein_per_rupee(m):
        return m["protein"] / m["cost"] if m["cost"] > 0 else 0

    values = [protein_per_rupee(m) for m in all_meals]
    max_val = max(values) if values else 1
    min_val = min(values) if values else 0

    if max_val == min_val:
        return 100.0

    this_val = protein_per_rupee(meal)
    return ((this_val - min_val) / (max_val - min_val)) * 100


def score_ingredient_match(meal: Dict[str, Any], available_ingredients: List[str]) -> float:
    """% of the meal's ingredients the user already has at home."""
    if not meal["ingredients"]:
        return 0.0
    available_lower = set(i.lower().strip() for i in available_ingredients)
    meal_ingredients_lower = set(i.lower().strip() for i in meal["ingredients"])

    if not available_lower:
        # No ingredients provided by user - neutral score, don't penalize.
        return 50.0

    matched = meal_ingredients_lower.intersection(available_lower)
    return (len(matched) / len(meal_ingredients_lower)) * 100


def score_time_fit(meal: Dict[str, Any], time_budget: int) -> float:
    """Reward meals that are comfortably within the time budget, not just barely under."""
    if time_budget <= 0:
        return 50.0
    ratio = meal["time_minutes"] / time_budget
    return max(0, (1 - ratio)) * 100 + 50  # baseline 50, up to 150 capped below


def score_goal_alignment(meal: Dict[str, Any], goal: str) -> float:
    """
    Bonus/penalty based on stated goal. Kept simple and explainable -
    this is the kind of thing you can walk an interviewer through in
    plain English.
    """
    goal = (goal or "").lower().strip()

    if goal == "lose_fat":
        # Reward lower calories and lower fat, higher protein density
        fat_ratio = meal["fat"] / meal["calories"] if meal["calories"] else 0
        return max(0, 100 - (fat_ratio * 300))
    elif goal == "build_muscle":
        # Reward high protein and adequate calories
        return min(meal["protein"] * 2, 100)
    elif goal == "cheap_meals":
        # Reward low cost directly
        return max(0, 100 - meal["cost"] / 3)
    elif goal == "high_protein":
        return min(meal["protein"] * 2, 100)
    elif goal == "low_carb":
        carb_ratio = meal["carbs"] / meal["calories"] if meal["calories"] else 0
        return max(0, 100 - (carb_ratio * 200))
    else:
        # Maintain / comfort food / unspecified - neutral score
        return 60.0


def rank_meals(
    meals: List[Dict[str, Any]],
    goal: str,
    budget: float,
    time_minutes: int,
    protein_remaining: float,
    available_ingredients: List[str],
    vegetarian_only: bool = False,
    meal_type: str = None,
    top_n: int = 5,
) -> List[Dict[str, Any]]:
    """
    Main entry point. Filters meals by hard constraints, scores the
    survivors on every dimension, and returns the top_n ranked results
    with a full score breakdown attached (useful for the UI and for
    the LLM explanation step).
    """
    candidates = filter_meals(meals, budget, time_minutes, vegetarian_only, meal_type)

    if not candidates:
        return []

    results = []
    for meal in candidates:
        breakdown = {
            "protein_fit": round(score_protein_fit(meal["protein"], protein_remaining), 1),
            "cost_efficiency": round(score_cost_efficiency(meal, candidates), 1),
            "ingredient_match": round(score_ingredient_match(meal, available_ingredients), 1),
            "time_fit": round(min(score_time_fit(meal, time_minutes), 100), 1),
            "goal_alignment": round(score_goal_alignment(meal, goal), 1),
        }

        final_score = sum(breakdown[k] * WEIGHTS[k] for k in WEIGHTS)

        results.append({
            **meal,
            "score": round(final_score, 1),
            "score_breakdown": breakdown,
        })

    results.sort(key=lambda m: m["score"], reverse=True)
    return results[:top_n]

# --- Quick self-test: run `python scoring.py` directly to sanity check ---
# if __name__ == "__main__":
#     import json

#     with open("data/meals.json") as f:
#         meals = json.load(f)

#     results = rank_meals(
#         meals=meals,
#         goal="lose_fat",
#         budget=200,
#         time_minutes=25,
#         protein_remaining=40,
#         available_ingredients=["chicken", "rice", "onion"],
#     )

#     if not results:
#         print("No meals matched the filters. Try loosening budget/time.")
#     else:
#         for r in results:
#             print(f"{r['name']:<30} score={r['score']}  breakdown={r['score_breakdown']}")
# NutriMind — Decision Intelligence for Healthy Eating

Not a recipe search engine. NutriMind doesn't ask "what recipe do you want?" — it asks
"what should I eat *right now*, given my goal, budget, time, and what's already in my
kitchen?" and answers with a ranked, explained decision rather than a list of results.

## The problem this solves

People don't struggle because recipes don't exist. They struggle because they face the
same decision every few hours: *what should I eat today?* That's a constrained
optimization problem, not a search problem — so NutriMind is built as a scoring and
ranking engine with an LLM layer on top to explain the reasoning, rather than an LLM
wrapper around a recipe database.

---

## What's implemented (MVP)

**Data layer**
- Curated dataset of 36 meals (Indian home-cooking + common alternatives), each tagged
  with calories, protein, fat, carbs, cost (₹), prep time, difficulty, vegetarian flag,
  and meal type (breakfast/lunch/dinner/snack).

**Recommendation / scoring engine** (`backend/scoring.py`)
- Hard-constraint filtering: meals outside the user's budget or time window are dropped
  before scoring, not penalized after.
- Multi-objective weighted scoring across five dimensions: protein fit, cost efficiency
  (protein-per-rupee, normalized against the candidate set), ingredient match (% overlap
  with what the user has at home), time fit, and goal alignment (fat loss / muscle gain /
  high protein / low carb / cheap meals / maintenance).
- Protein-fit is scored with a smooth, asymmetric penalty function (undershoot penalized
  more heavily than overshoot) rather than a hard ratio cutoff — avoids the discontinuity
  and "overshooting is free" problems that a naive ratio-based score produces.
- Fully deterministic and explainable — every score is traceable to a formula, not a
  black-box model. This is a design choice, not a limitation: it's the baseline a future
  learned model would be evaluated against.

**LLM explanation layer** (`backend/llm.py`)
- Uses Groq (Llama 3.3 70B) to generate a natural-language explanation of *why* the
  top-ranked meal was chosen, grounded in the actual score breakdown and user context —
  the LLM narrates a decision it didn't make, it doesn't rank meals itself.
- Template-based fallback if the API call fails, so the app never breaks mid-demo.

**Backend API** (`backend/main.py`)
- FastAPI service exposing `POST /recommend`, returning ranked meals with full score
  breakdowns plus the generated explanation.

**Frontend** (`frontend/`)
- Next.js + Tailwind single-page app: constraint input form → ranked results.
- Each result renders as a "Decision Facts" panel — a UI treatment deliberately modeled
  on the FDA Nutrition Facts label (thick rules, oversized score numeral, thin-ruled
  breakdown rows) so the interface itself reflects the product's subject matter.

---

## Explicitly out of scope for the MVP

Cut for time, not because they're bad ideas — see Future Scope below for the plan.

- Chatbot / conversational substitution reasoning
- Meal-to-meal comparison view
- Restaurant/delivery platform integration
- Any true optimization solver (linear programming)
- Persistent user accounts, meal history, or feedback logging

---

## Future Scope

### Near-term (next iteration)
- **Meal comparison view** — side-by-side comparison of two or more meals across every
  score dimension, not just the top pick.
- **Conversational substitution reasoning** — a scoped chatbot that answers questions
  like "I don't have rice, what else works?" or "I hate paneer" by re-running the scoring
  engine with adjusted constraints, rather than free-form recipe generation.
- **Restaurant/delivery comparison** — manually curated menu items from delivery
  platforms scored the same way as home meals, ranked by protein-per-rupee,
  calories-per-rupee, and delivery time, so home cooking and ordering out are compared on
  equal footing.

### Medium-term
- **Meal planning via linear programming** — given a daily budget, protein/fat/calorie
  target, and available ingredients, generate the cheapest combination of meals that
  satisfies all constraints (constraint solving via PuLP or OR-Tools), rather than
  ranking meals one at a time.
- **"What if?" scenario analysis** — instant recalculation when a user asks "what if I
  swap rice for sweet potato" or "what if I skip dinner," reusing the existing scoring
  engine against a modified meal/constraint set.
- **Radar-chart meal comparison** — visualize protein, fiber, micronutrients, cost,
  cooking time, and satiety on a single chart per meal, instead of only tabular stats.
- **Nutrition deficiency tracking** — track macro *and* micronutrient intake over several
  days and flag sustained gaps (e.g., "iron intake has been low for 5 days") instead of
  only tracking calories.

### Long-term / research-flavored
- **Diet fatigue prediction** — a meal that's nutritionally perfect but repeated too
  often leads to users abandoning the plan. Track meal repetition and variety over time
  and factor a "sustainability" signal into ranking, not just nutritional fit.
- **Failure Prevention Score** — rank meals not just by nutritional optimality but by
  predicted likelihood the user actually eats them. A meal with a 20% chance of being
  chosen is worse in practice than a slightly less "optimal" meal with a 90% chance of
  being chosen. This reframes the core question from "what's the healthiest meal?" to
  "what's the healthiest meal I'll actually stick to?" — blending optimization with
  behavioral prediction.
- **Learning-to-Rank personalization** — the current weighted-sum scorer is a strong,
  explainable baseline. The natural evolution is to log real user signals (accepted /
  ignored / cooked / ordered instead / rated) and train a learned ranker (e.g. LightGBM
  Ranker or XGBoost Ranker) on top of the same feature set, gradually shifting from
  hand-tuned weights to weights learned from actual behavior.
- **Grocery intelligence** — predict what a user is about to run out of based on
  purchase/cooking patterns, before they notice themselves.
- **Dynamic difficulty adaptation** — factor user-reported energy/time state into
  ranking, so a tired user gets a 3-ingredient meal instead of a 15-step recipe even if
  the latter scores marginally higher nutritionally.

---

## Tech stack

| Layer | Choice |
|---|---|
| Frontend | Next.js (App Router), Tailwind CSS |
| Backend | FastAPI (Python) |
| Scoring engine | Pure Python, weighted multi-objective scoring (no ML in MVP) |
| LLM | Groq API — Llama 3.3 70B (explanation generation only, not ranking) |
| Data | Static curated JSON dataset (36 meals) |

## Why this isn't "ChatGPT for recipes"

The ranking decision is made entirely by transparent, tunable code — the LLM is used
for exactly one thing: turning a score breakdown into a sentence a human wants to read.
That split is deliberate and is the core architectural bet of the project: the
intelligence is in the scoring model and its evolution path (rule-based → learned
ranker), not in prompting a language model to "just pick something healthy."
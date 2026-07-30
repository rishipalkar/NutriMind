<div align="center">

# 🥗 NutriMind
### Decision Intelligence for Healthy Eating

**Not a recipe search engine. A meal decision engine.**

Given your **goal**, **budget**, **available ingredients**, and **time**, NutriMind recommends **what you should eat right now** and explains **why**.

Built with **Next.js**, **FastAPI**, and **Llama 3.3 (Groq)**.

[Live Demo](YOUR_DEMO_LINK) • [Frontend](YOUR_FRONTEND_LINK) • [Backend API](YOUR_BACKEND_LINK)

</div>

---

# 📖 Overview

Most food apps solve the wrong problem.

They assume users know what they want and simply search for recipes.

NutriMind approaches eating as a **decision-making problem** rather than a search problem.

Instead of asking:

> *"Which recipe do you want?"*

NutriMind asks:

> *"Given your goal, budget, available ingredients, and available time... what is the smartest meal you can make right now?"*

It ranks meals using a transparent scoring engine and then uses an LLM only to explain the reasoning behind the recommendation.

---

# ✨ Why NutriMind is Different

Unlike most AI food apps, **the LLM never decides what to recommend.**

The recommendation comes from a deterministic multi-objective ranking engine.

The language model only converts the score breakdown into an explanation humans enjoy reading.

```
                User Constraints
                      │
                      ▼
          Rule-Based Scoring Engine
     (Ranking + Optimization Logic)
                      │
                      ▼
              Best Ranked Meal
                      │
                      ▼
          Llama 3.3 Explanation Layer
                      │
                      ▼
          Human-friendly Recommendation
```

This architecture makes recommendations

- Explainable
- Deterministic
- Reproducible
- Easy to improve over time

---

# 🚀 Features

## 🥘 Intelligent Meal Recommendation

Instead of recipe search, NutriMind recommends meals based on:

- 🎯 Fitness goal
- 💰 Budget
- ⏱ Available cooking time
- 🥬 Ingredients already at home
- 🍗 Protein requirements

---

## ⚙️ Multi-Objective Scoring Engine

Every candidate meal is evaluated using multiple scoring dimensions.

| Dimension | Description |
|-----------|-------------|
| Protein Fit | Smooth asymmetric scoring around target protein |
| Cost Efficiency | Protein-per-rupee normalized across candidates |
| Ingredient Match | Percentage of available ingredients already present |
| Time Fit | Preference for meals within available cooking time |
| Goal Alignment | Fat loss, muscle gain, maintenance, low carb, etc. |

---

## 🚫 Hard Constraint Filtering

Meals violating constraints are removed **before scoring**, not merely penalized.

Examples:

- Over budget
- Too much cooking time
- Wrong meal category

This keeps recommendations realistic.

---

## 🧠 Explainable AI

Every recommendation includes:

- Final score
- Individual score breakdown
- Natural language explanation

Generated using:

> **Groq + Llama 3.3 70B**

The explanation is grounded on actual scoring values—not hallucinated.

---

## 🖥 Decision Facts UI

Instead of displaying plain cards, recommendations are presented as a **Decision Facts panel**, inspired by the FDA Nutrition Facts label.

The interface mirrors the product philosophy:

> transparent decisions instead of black-box AI.

---

# 🏗 Architecture

```
                Frontend (Next.js)
                        │
                        ▼
             FastAPI Recommendation API
                        │
      ┌─────────────────┴─────────────────┐
      ▼                                   ▼
 Rule-Based Scoring Engine         Llama 3.3 (Groq)
      │                           Explanation Layer
      └──────────────┬─────────────────────┘
                     ▼
          Ranked Recommendation
```

---

# 📂 Project Structure

```text
NutriMind/
│
├── backend/
│   ├── main.py
│   ├── scoring.py
│   ├── llm.py
│   ├── meals.json
│   └── requirements.txt
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── public/
│   └── package.json
│
└── README.md
```

---

# ⚡ Tech Stack

| Layer | Technology |
|--------|------------|
| Frontend | Next.js (App Router) |
| Styling | Tailwind CSS |
| Backend | FastAPI |
| Recommendation Engine | Pure Python |
| LLM | Groq API (Llama 3.3 70B) |
| Dataset | Curated JSON (36 meals) |

---

# 🧮 Recommendation Engine

Unlike an LLM-based chatbot, NutriMind computes recommendations using explicit scoring formulas.

The pipeline:

```
Candidate Meals
      │
      ▼
Hard Constraint Filtering
      │
      ▼
Feature Scoring
      │
      ▼
Weighted Score
      │
      ▼
Meal Ranking
      │
      ▼
Top Recommendation
      │
      ▼
LLM Explanation
```

### Current Features Used

- Protein fit
- Protein per rupee
- Ingredient overlap
- Cooking time
- User goal alignment

The scoring engine is completely deterministic and explainable.

---

# 📸 Screenshots

| Home | Recommendation |
|------|---------------|
| Add Screenshot | Add Screenshot |

---

# 🛠 Running Locally

## Backend

```bash
cd backend

pip install -r requirements.txt

uvicorn main:app --reload
```

Backend runs at

```
http://localhost:8000
```

---

## Frontend

```bash
cd frontend

npm install

npm run dev
```

Frontend runs at

```
http://localhost:3000
```

---

# 🔮 Future Roadmap

### Near Term

- Meal comparison
- Conversational substitutions
- Delivery platform recommendations

---

### Medium Term

- Linear Programming meal planner
- What-if scenario simulation
- Radar chart visualization
- Micronutrient deficiency tracking

---

### Long Term

- Learning-to-Rank personalization
- Failure Prevention Score
- Diet fatigue prediction
- Grocery intelligence
- Dynamic difficulty adaptation

---

# 🎯 Why This Project Matters

NutriMind is designed around one simple belief:

> Healthy eating is fundamentally a decision-making problem.

Rather than asking an LLM to invent meal suggestions, NutriMind separates **decision logic** from **language generation**.

Today:

- deterministic scoring

Tomorrow:

- data-driven ranking

Eventually:

- personalized decision intelligence powered by real user behavior.

---

# 📜 License

MIT License

---

<div align="center">

Made with ❤️ using **Next.js**, **FastAPI**, and **Llama 3.3**

</div>

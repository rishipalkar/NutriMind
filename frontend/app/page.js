"use client";

import { useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const GOAL_OPTIONS = [
  { value: "lose_fat", label: "Lose Fat" },
  { value: "build_muscle", label: "Build Muscle" },
  { value: "high_protein", label: "High Protein" },
  { value: "low_carb", label: "Low Carb" },
  { value: "cheap_meals", label: "Cheap Meals" },
  { value: "maintain", label: "Maintain Weight" },
];

export default function Home() {
  const [form, setForm] = useState({
    goal: "lose_fat",
    budget: 200,
    time_minutes: 25,
    protein_remaining: 40,
    ingredients: "chicken, rice, onion",
    vegetarian_only: false,
  });

  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  function updateField(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResults(null);

    const payload = {
      goal: form.goal,
      budget: Number(form.budget),
      time_minutes: Number(form.time_minutes),
      protein_remaining: Number(form.protein_remaining),
      available_ingredients: form.ingredients
        .split(",")
        .map((i) => i.trim())
        .filter(Boolean),
      vegetarian_only: form.vegetarian_only,
      meal_type: null,
    };

    try {
      const res = await fetch(`${API_URL}/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "No meals matched. Loosen your constraints.");
      }

      const data = await res.json();
      setResults(data);
    } catch (err) {
      setError(err.message || "Couldn't reach the server. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-paper text-ink">
      <div className="max-w-2xl mx-auto px-5 py-14">
        {/* --- Header --- */}
        <header className="mb-10 border-b-4 border-ink pb-4">
          <p className="font-mono text-xs tracking-widest uppercase text-ink/50 mb-1">
            Decision Intelligence — Eating
          </p>
          <h1 className="font-display text-4xl sm:text-5xl leading-none">NutriMind</h1>
          <p className="mt-3 text-ink/60 max-w-md">
            Tell it your constraints. It ranks what to eat, and shows the math behind the pick.
          </p>
        </header>

        {/* --- Input Form --- */}
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block font-mono text-xs uppercase tracking-wide text-ink/60 mb-1.5">
              Goal
            </label>
            <select
              value={form.goal}
              onChange={(e) => updateField("goal", e.target.value)}
              className="w-full bg-transparent border border-line rounded-none px-3 py-2.5 focus:outline-none focus:border-ink transition-colors"
            >
              {GOAL_OPTIONS.map((g) => (
                <option key={g.value} value={g.value}>
                  {g.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Field label="Budget (₹)">
              <input
                type="number"
                min="1"
                value={form.budget}
                onChange={(e) => updateField("budget", e.target.value)}
                className="w-full bg-transparent border border-line px-3 py-2.5 font-mono focus:outline-none focus:border-ink transition-colors"
              />
            </Field>
            <Field label="Time (min)">
              <input
                type="number"
                min="1"
                value={form.time_minutes}
                onChange={(e) => updateField("time_minutes", e.target.value)}
                className="w-full bg-transparent border border-line px-3 py-2.5 font-mono focus:outline-none focus:border-ink transition-colors"
              />
            </Field>
          </div>

          <Field label="Protein still needed today (g)">
            <input
              type="number"
              min="0"
              value={form.protein_remaining}
              onChange={(e) => updateField("protein_remaining", e.target.value)}
              className="w-full bg-transparent border border-line px-3 py-2.5 font-mono focus:outline-none focus:border-ink transition-colors"
            />
          </Field>

          <Field label="Ingredients already at home">
            <input
              type="text"
              value={form.ingredients}
              onChange={(e) => updateField("ingredients", e.target.value)}
              placeholder="chicken, rice, onion"
              className="w-full bg-transparent border border-line px-3 py-2.5 focus:outline-none focus:border-ink transition-colors"
            />
          </Field>

          <label className="flex items-center gap-2.5 cursor-pointer">
            <input
              type="checkbox"
              checked={form.vegetarian_only}
              onChange={(e) => updateField("vegetarian_only", e.target.checked)}
              className="h-4 w-4 accent-ink"
            />
            <span className="text-sm text-ink/70">Vegetarian only</span>
          </label>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-ink hover:bg-ink/90 disabled:bg-ink/40 text-paper font-mono uppercase tracking-wide text-sm py-3.5 transition-colors"
          >
            {loading ? "Calculating…" : "Get My Meal"}
          </button>
        </form>

        {/* --- Error --- */}
        {error && (
          <div className="mt-6 border-l-4 border-alert bg-alert/5 px-4 py-3 text-sm text-alert">
            {error}
          </div>
        )}

        {/* --- Results --- */}
        {results && (
          <div className="mt-12 space-y-8">
            <div className="border-l-4 border-signal bg-signal/8 px-5 py-4">
              <p className="font-mono text-xs uppercase tracking-widest text-signal mb-1.5">
                Why this meal
              </p>
              <p className="text-ink/90 leading-relaxed">{results.top_pick_explanation}</p>
            </div>

            <div className="space-y-6">
              {results.ranked_meals.map((meal, idx) => (
                <DecisionFactsPanel key={meal.id} meal={meal} rank={idx + 1} />
              ))}
            </div>
          </div>
        )}
      </div>
    </main>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <label className="block font-mono text-xs uppercase tracking-wide text-ink/60 mb-1.5">
        {label}
      </label>
      {children}
    </div>
  );
}

/* --- The signature element: a meal card styled like a Nutrition Facts panel --- */
function DecisionFactsPanel({ meal, rank }) {
  const breakdown = meal.score_breakdown;
  const isTop = rank === 1;

  return (
    <div
      className={`bg-white border-2 ${
        isTop ? "border-ink" : "border-line"
      } px-5 py-4`}
    >
      {/* Eyebrow */}
      <div className="flex items-center justify-between border-b border-ink pb-1.5 mb-1">
        <p className="font-mono text-[11px] uppercase tracking-widest text-ink/50">
          {isTop ? "Top Recommendation" : `Rank ${rank}`}
        </p>
        {isTop && (
          <span className="font-mono text-[11px] uppercase tracking-widest text-signal">
            ★ Best Fit
          </span>
        )}
      </div>

      {/* Title */}
      <h3 className="font-display text-xl leading-tight mt-2">{meal.name}</h3>
      <p className="text-sm text-ink/50 mt-1 mb-3">{meal.ingredients.join(", ")}</p>

      {/* Giant score numeral, "Calories line" style */}
      <div className="flex items-baseline justify-between border-t-4 border-b-4 border-ink py-2.5 my-2">
        <span className="font-mono text-sm uppercase tracking-wide text-ink/60">
          Decision Score
        </span>
        <span className="font-display text-4xl">{meal.score}</span>
      </div>

      {/* Macro row, %DV-column style */}
      <div className="grid grid-cols-3 gap-3 py-3 border-b border-line font-mono text-sm">
        <MacroStat label="Protein" value={`${meal.protein}g`} />
        <MacroStat label="Calories" value={meal.calories} />
        <MacroStat label="Cost" value={`₹${meal.cost}`} />
        <MacroStat label="Time" value={`${meal.time_minutes}m`} />
        <MacroStat label="Fat" value={`${meal.fat}g`} />
        <MacroStat label="Carbs" value={`${meal.carbs}g`} />
      </div>

      {/* Score breakdown, thin-ruled rows */}
      <div className="mt-3 space-y-2">
        {Object.entries(breakdown).map(([key, value]) => (
          <ScoreRow key={key} label={formatLabel(key)} value={value} />
        ))}
      </div>
    </div>
  );
}

function MacroStat({ label, value }) {
  return (
    <div className="flex justify-between border-b border-dotted border-line/0">
      <span className="text-ink/50">{label}</span>
      <span className="text-ink">{value}</span>
    </div>
  );
}

function ScoreRow({ label, value }) {
  const low = value < 40;
  return (
    <div className="flex items-center gap-3">
      <span className="font-mono text-xs text-ink/50 w-32 shrink-0">{label}</span>
      <div className="flex-1 h-1.5 bg-line/60 relative">
        <div
          className={`h-1.5 absolute left-0 top-0 ${low ? "bg-alert" : "bg-signal"}`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
      <span className="font-mono text-xs w-8 text-right text-ink/70">{value}</span>
    </div>
  );
}

function formatLabel(key) {
  return key
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");
}
"""
core/adomc.py
=============
Méthodes ADOMC (Aide à la Décision MultiCritère) :
  1. SAW  – Simple Additive Weighting
  2. TOPSIS – Technique for Order Preference by Similarity to Ideal Solution
  3. Rapport de synthèse pour le décideur
"""

from typing import List, Dict, Any
import math


# ─────────────────────────────────────────────
#  Utilitaires de normalisation
# ─────────────────────────────────────────────

def _normalize_minmax(values: List[float]) -> List[float]:
    """Normalisation min-max → [0, 1]."""
    mn, mx = min(values), max(values)
    if mx == mn:
        return [0.5] * len(values)
    return [(v - mn) / (mx - mn) for v in values]

def _normalize_vector(values: List[float]) -> List[float]:
    """Normalisation euclidienne (pour TOPSIS)."""
    norm = math.sqrt(sum(v ** 2 for v in values))
    if norm == 0:
        return [0.0] * len(values)
    return [v / norm for v in values]


# ─────────────────────────────────────────────
#  1. SAW – Simple Additive Weighting
# ─────────────────────────────────────────────

def compute_saw_scores(
    solutions: List[dict],
    weights: Dict[str, float],
    criteria_config: Dict[str, Any]
) -> List[dict]:
    """
    Score SAW normalisé [0, 1] pour chaque solution.
    Les critères "min" sont inversés avant normalisation.
    """
    crits = list(weights.keys())
    total_weight = sum(abs(w) for w in weights.values())
    if total_weight == 0:
        total_weight = 1

    # Extraction + inversion des critères min
    raw: Dict[str, List[float]] = {}
    for c in crits:
        vals = [s["metrics"].get(c, 0) for s in solutions]
        if criteria_config.get(c, {}).get("type") == "min":
            mx = max(vals) if max(vals) != 0 else 1
            vals = [mx - v for v in vals]   # inversion
        raw[c] = vals

    # Normalisation min-max par critère
    norm: Dict[str, List[float]] = {c: _normalize_minmax(raw[c]) for c in crits}

    for i, sol in enumerate(solutions):
        score = sum(norm[c][i] * abs(weights[c]) for c in crits if c in norm)
        sol["global_score_saw"] = round(score / total_weight, 4)

    return sorted(solutions, key=lambda x: x.get("global_score_saw", 0), reverse=True)


# ─────────────────────────────────────────────
#  2. TOPSIS
# ─────────────────────────────────────────────

def compute_topsis_scores(
    solutions: List[dict],
    weights: Dict[str, float],
    criteria_config: Dict[str, Any]
) -> List[dict]:
    """
    Score TOPSIS : proximité relative à la solution idéale positive.
    Score → 1 : meilleur  |  Score → 0 : pire
    """
    crits = [c for c in weights if c in (solutions[0]["metrics"] if solutions else {})]
    if not crits:
        return solutions

    # Normalisation euclidienne par critère
    raw: Dict[str, List[float]] = {
        c: [s["metrics"].get(c, 0) for s in solutions]
        for c in crits
    }
    norm_vec: Dict[str, List[float]] = {c: _normalize_vector(raw[c]) for c in crits}

    # Pondération
    w: Dict[str, List[float]] = {
        c: [v * abs(weights.get(c, 1)) for v in norm_vec[c]]
        for c in crits
    }

    # Solutions idéale positive (A+) et négative (A-)
    a_pos: Dict[str, float] = {}
    a_neg: Dict[str, float] = {}
    for c in crits:
        col = w[c]
        if criteria_config.get(c, {}).get("type") == "max":
            a_pos[c] = max(col)
            a_neg[c] = min(col)
        else:  # min
            a_pos[c] = min(col)
            a_neg[c] = max(col)

    # Distances et score de proximité
    for i, sol in enumerate(solutions):
        d_pos = math.sqrt(sum((w[c][i] - a_pos[c]) ** 2 for c in crits))
        d_neg = math.sqrt(sum((w[c][i] - a_neg[c]) ** 2 for c in crits))
        denom = d_pos + d_neg
        sol["global_score_topsis"] = round(d_neg / denom, 4) if denom > 0 else 0.0
        sol["distance_ideal_pos"]  = round(d_pos, 4)
        sol["distance_ideal_neg"]  = round(d_neg, 4)

    return sorted(solutions, key=lambda x: x.get("global_score_topsis", 0), reverse=True)


# ─────────────────────────────────────────────
#  3. Rapport de synthèse
# ─────────────────────────────────────────────

def build_decision_report(
    pareto_solutions: List[dict],
    weights: Dict[str, float],
    criteria_config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Génère un rapport structuré pour le décideur :
      - Classements SAW et TOPSIS
      - Consensus (accord entre méthodes)
      - Solution recommandée
      - Analyse de robustesse (écart entre scores)
    """
    if not pareto_solutions:
        return {"error": "Aucune solution Pareto disponible."}

    saw    = compute_saw_scores([dict(s) for s in pareto_solutions], weights, criteria_config)
    topsis = compute_topsis_scores([dict(s) for s in pareto_solutions], weights, criteria_config)

    saw_ranking    = {s["id"]: rank + 1 for rank, s in enumerate(saw)}
    topsis_ranking = {s["id"]: rank + 1 for rank, s in enumerate(topsis)}

    # Consensus : moyenne des rangs
    consensus = []
    for sol in pareto_solutions:
        sid = sol["id"]
        avg_rank = (saw_ranking.get(sid, 999) + topsis_ranking.get(sid, 999)) / 2
        consensus.append({"id": sid, "name": sol["name"], "avg_rank": avg_rank})
    consensus.sort(key=lambda x: x["avg_rank"])

    recommended_id = consensus[0]["id"] if consensus else None
    recommended    = next((s for s in pareto_solutions if s["id"] == recommended_id), None)

    # Robustesse : variance entre SAW et TOPSIS
    robustness = []
    for sol in pareto_solutions:
        sid = sol["id"]
        diff = abs(saw_ranking.get(sid, 0) - topsis_ranking.get(sid, 0))
        robustness.append({
            "id"           : sid,
            "name"         : sol["name"],
            "rank_saw"     : saw_ranking.get(sid),
            "rank_topsis"  : topsis_ranking.get(sid),
            "rank_diff"    : diff,
            "stable"       : diff <= 2
        })

    return {
        "recommended_solution": recommended,
        "saw_ranking"         : saw,
        "topsis_ranking"      : topsis,
        "consensus_ranking"   : consensus,
        "robustness"          : robustness,
        "nb_pareto_solutions" : len(pareto_solutions),
    }
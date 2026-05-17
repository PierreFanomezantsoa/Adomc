"""
api/endpoints.py
================
Routes FastAPI exposant toutes les fonctionnalités ADOMC.
"""

from fastapi import APIRouter, Query
from typing import Optional, Dict
from pydantic import BaseModel

from core.local_search import run_optimization
from core.pareto import (
    build_dominance_matrix,
    get_pareto_front,
    compute_crowding_distance,
    enrich_solutions,
)
from core.adomc import build_decision_report, compute_saw_scores, compute_topsis_scores

router = APIRouter()

# ── Configuration des critères ──────────────────────────────────────────────
CRITERIA_CONFIG = {
    "cost"       : {"type": "min", "label": "Coût (k€)",         "unit": "k€"},
    "impact"     : {"type": "min", "label": "Impact environnemental", "unit": "pts"},
    "access"     : {"type": "max", "label": "Accessibilité",      "unit": "%"},
    "duration"   : {"type": "min", "label": "Durée travaux",      "unit": "mois"},
    "reliability": {"type": "max", "label": "Fiabilité",          "unit": "%"},
}

DEFAULT_WEIGHTS = {
    "cost"       : 0.30,
    "impact"     : 0.20,
    "access"     : 0.25,
    "duration"   : 0.10,
    "reliability": 0.15,
}


class WeightRequest(BaseModel):
    weights: Optional[Dict[str, float]] = None
    iterations: int = 100
    algorithm: str = "sa"   # "hc" | "sa" | "ts" | "all"


# ── /solve ───────────────────────────────────────────────────────────────────

@router.post("/solve")
async def solve_transport_problem(body: WeightRequest):
    """
    Pipeline complet ADOMC :
      1. Recherche locale (SA/Tabou/HC)
      2. Matrice de dominance de Pareto
      3. Rangs de Pareto + distance de crowding
      4. Scores SAW & TOPSIS
      5. Rapport de recommandation
    """
    weights = body.weights or DEFAULT_WEIGHTS

    # 1. Génération de solutions
    raw_solutions = run_optimization(body.iterations, algorithm=body.algorithm)

    # 2. Matrice de dominance complète
    dom_data = build_dominance_matrix(raw_solutions, CRITERIA_CONFIG)

    # 3. Enrichissement (rangs, scores de dominance…)
    raw_solutions = enrich_solutions(raw_solutions, dom_data)

    # 4. Scores SAW & TOPSIS sur l'ensemble des solutions
    scored_solutions = [dict(s) for s in raw_solutions]
    saw_solutions = compute_saw_scores(scored_solutions, weights, CRITERIA_CONFIG)
    topsis_solutions = compute_topsis_scores(scored_solutions, weights, CRITERIA_CONFIG)
    saw_map = {s["id"]: s.get("global_score_saw", 0) for s in saw_solutions}
    topsis_map = {s["id"]: s.get("global_score_topsis", 0) for s in topsis_solutions}
    for sol in raw_solutions:
        sid = sol["id"]
        sol["saw"] = saw_map.get(sid, 0)
        sol["topsis"] = topsis_map.get(sid, 0)
        sol["global_score_saw"] = sol["saw"]
        sol["global_score_topsis"] = sol["topsis"]
        sol["dominates"] = dom_data["dominance_counts"].get(sid, 0)
        sol["dominance_score"] = sol["dominates"]
        sol["dominated_by"] = dom_data["dominated_by"].get(sid, 0)
        sol["dominatedBy"] = sol["dominated_by"]

    # 5. Distance de crowding (front de Pareto uniquement)
    pareto_solutions = [s for s in raw_solutions if s.get("is_pareto")]
    crowding = compute_crowding_distance(pareto_solutions, CRITERIA_CONFIG)
    for sol in raw_solutions:
        sol["crowding_distance"] = round(min(crowding.get(sol["id"], 0), 100), 4)

    # 6. Rapport décisionnel
    report = build_decision_report(pareto_solutions, weights, CRITERIA_CONFIG)

    # 6. Construction de la réponse
    pareto_layers_full = []
    for layer_ids in dom_data["pareto_layers"]:
        layer = [s for s in raw_solutions if s["id"] in layer_ids]
        pareto_layers_full.append(layer)

    return {
        "all_solutions"    : raw_solutions,
        "pareto_front"     : [s for s in raw_solutions if s.get("is_pareto")],
        "pareto_layers"    : pareto_layers_full,
        "dominance_matrix" : {
            "solution_ids"    : dom_data["solution_ids"],
            "solution_names"  : dom_data["solution_names"],
            "matrix"          : dom_data["matrix"],
            "pareto_ranks"    : dom_data["pareto_ranks"],
            "dominance_counts": dom_data["dominance_counts"],
            "dominated_by"    : dom_data["dominated_by"],
        },
        "decision_report"  : report,
        "criteria_config"  : CRITERIA_CONFIG,
        "weights_used"     : weights,
        "summary"          : {
            "total_solutions"  : len(raw_solutions),
            "pareto_solutions" : len(pareto_solutions),
            "pareto_layers"    : len(dom_data["pareto_layers"]),
            "algorithm"        : body.algorithm,
        }
    }


# ── /solve GET (compatibilité) ───────────────────────────────────────────────

@router.get("/solve")
async def solve_get(
    iter: int = Query(100, ge=10, le=500),
    algorithm: str = Query("sa")
):
    body = WeightRequest(iterations=iter, algorithm=algorithm)
    return await solve_transport_problem(body)


# ── /dominance-matrix ────────────────────────────────────────────────────────

@router.get("/dominance-matrix")
async def get_dominance_matrix(
    iter: int = Query(30, ge=5, le=100),
    algorithm: str = Query("sa")
):
    """
    Retourne uniquement la matrice de dominance (format compact pour affichage).
    """
    raw = run_optimization(iter, algorithm=algorithm)
    dom = build_dominance_matrix(raw, CRITERIA_CONFIG)
    raw = enrich_solutions(raw, dom)

    return {
        "solution_ids"    : dom["solution_ids"],
        "solution_names"  : dom["solution_names"],
        "matrix"          : dom["matrix"],
        "pareto_ranks"    : dom["pareto_ranks"],
        "dominance_counts": dom["dominance_counts"],
        "dominated_by"    : dom["dominated_by"],
        "pareto_layers"   : dom["pareto_layers"],
        "solutions"       : raw,
        "criteria_config" : CRITERIA_CONFIG,
    }


# ── /criteria ────────────────────────────────────────────────────────────────

@router.get("/criteria")
async def get_criteria():
    return {"criteria": CRITERIA_CONFIG, "default_weights": DEFAULT_WEIGHTS}
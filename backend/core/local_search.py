"""
core/local_search.py
====================
Métaheuristiques pour l'exploration de l'espace des solutions :
  - Hill Climbing stochastique (baseline)
  - Recuit Simulé (Simulated Annealing)
  - Recherche Tabou (Tabu Search)
"""

import random
import uuid
import math
from typing import List, Dict, Tuple


# ─────────────────────────────────────────────
#  Génération de voisins
# ─────────────────────────────────────────────

def generate_neighbor(current_metrics: dict, perturbation: float = 1.0) -> dict:
    """Génère une solution voisine par perturbation aléatoire."""
    return {
        "cost"        : max(50,  current_metrics["cost"]   + random.gauss(0, 40 * perturbation)),
        "impact"      : max(1,   current_metrics["impact"] + random.gauss(0, 6  * perturbation)),
        "access"      : min(100, max(0, current_metrics["access"] + random.gauss(0, 4 * perturbation))),
        "duration"    : max(5,   current_metrics["duration"] + random.gauss(0, 5 * perturbation)),
        "reliability" : min(100, max(0, current_metrics["reliability"] + random.gauss(0, 3 * perturbation))),
    }

def metrics_to_tuple(m: dict) -> tuple:
    return (round(m["cost"], 1), round(m["impact"], 1),
            round(m["access"], 1), round(m["duration"], 1), round(m["reliability"], 1))


# ─────────────────────────────────────────────
#  1. Hill Climbing stochastique
# ─────────────────────────────────────────────

def run_hill_climbing(iterations: int = 100) -> List[dict]:
    solutions = []
    current = {"cost": 500.0, "impact": 50.0, "access": 60.0, "duration": 30.0, "reliability": 75.0}
    for i in range(iterations):
        new_metrics = generate_neighbor(current)
        solutions.append({"id": str(uuid.uuid4())[:8], "name": f"HC-{i}", "metrics": new_metrics})
        current = new_metrics
    return solutions


# ─────────────────────────────────────────────
#  2. Recuit Simulé
# ─────────────────────────────────────────────

def _energy(metrics: dict, criteria_config: dict) -> float:
    """Énergie scalaire (somme pondérée brute) pour le recuit."""
    score = 0.0
    for crit, cfg in criteria_config.items():
        v = metrics.get(crit, 0)
        score += v if cfg["type"] == "min" else -v
    return score

def run_simulated_annealing(
    iterations: int = 100,
    T0: float = 1000.0,
    cooling: float = 0.97,
    criteria_config: dict = None
) -> List[dict]:
    if criteria_config is None:
        criteria_config = {
            "cost": {"type": "min"}, "impact": {"type": "min"},
            "access": {"type": "max"}, "duration": {"type": "min"}, "reliability": {"type": "max"}
        }
    solutions = []
    current = {"cost": 500.0, "impact": 50.0, "access": 60.0, "duration": 30.0, "reliability": 75.0}
    T = T0
    e_current = _energy(current, criteria_config)

    for i in range(iterations):
        neighbor = generate_neighbor(current)
        e_neighbor = _energy(neighbor, criteria_config)
        delta = e_neighbor - e_current

        # Acceptation Metropolis
        if delta < 0 or random.random() < math.exp(-delta / max(T, 1e-9)):
            current, e_current = neighbor, e_neighbor

        solutions.append({
            "id"     : str(uuid.uuid4())[:8],
            "name"   : f"SA-{i}",
            "metrics": dict(current),
            "temperature": round(T, 2)
        })
        T *= cooling

    return solutions


# ─────────────────────────────────────────────
#  3. Recherche Tabou
# ─────────────────────────────────────────────

def run_tabu_search(
    iterations: int = 100,
    tabu_tenure: int = 10,
    neighborhood_size: int = 5,
    criteria_config: dict = None
) -> List[dict]:
    if criteria_config is None:
        criteria_config = {
            "cost": {"type": "min"}, "impact": {"type": "min"},
            "access": {"type": "max"}, "duration": {"type": "min"}, "reliability": {"type": "max"}
        }

    solutions = []
    current = {"cost": 500.0, "impact": 50.0, "access": 60.0, "duration": 30.0, "reliability": 75.0}
    best    = dict(current)
    e_best  = _energy(best, criteria_config)
    tabu_list: List[tuple] = []

    for i in range(iterations):
        # Générer voisinage
        neighbors = [generate_neighbor(current) for _ in range(neighborhood_size)]

        # Trier par énergie, exclure les tabous
        neighbors.sort(key=lambda m: _energy(m, criteria_config))
        chosen = None
        for nb in neighbors:
            key = metrics_to_tuple(nb)
            if key not in tabu_list:
                chosen = nb
                break
        if chosen is None:
            chosen = neighbors[0]   # aspiration : prendre le meilleur même tabou

        # Mise à jour liste taboue
        tabu_list.append(metrics_to_tuple(current))
        if len(tabu_list) > tabu_tenure:
            tabu_list.pop(0)

        current = chosen
        e_chosen = _energy(chosen, criteria_config)
        if e_chosen < e_best:
            best, e_best = dict(chosen), e_chosen

        solutions.append({
            "id"     : str(uuid.uuid4())[:8],
            "name"   : f"TS-{i}",
            "metrics": dict(current),
            "tabu_size": len(tabu_list)
        })

    return solutions


# ─────────────────────────────────────────────
#  4. Point d'entrée unifié
# ─────────────────────────────────────────────

def run_optimization(
    iterations: int = 100,
    algorithm: str = "sa"
) -> List[dict]:
    """
    Lance l'algorithme choisi.
    algorithm : "hc" | "sa" | "ts" | "all"
    """
    criteria_config = {
        "cost"       : {"type": "min"},
        "impact"     : {"type": "min"},
        "access"     : {"type": "max"},
        "duration"   : {"type": "min"},
        "reliability": {"type": "max"},
    }

    if algorithm == "hc":
        return run_hill_climbing(iterations)
    elif algorithm == "ts":
        return run_tabu_search(iterations, criteria_config=criteria_config)
    elif algorithm == "all":
        # Mix des trois algorithmes
        n = iterations // 3
        hc = run_hill_climbing(n)
        sa = run_simulated_annealing(n, criteria_config=criteria_config)
        ts = run_tabu_search(n, criteria_config=criteria_config)
        return hc + sa + ts
    else:  # "sa" par défaut
        return run_simulated_annealing(iterations, criteria_config=criteria_config)
"""
core/pareto.py
==============
Logique complète de dominance de Pareto :
  - Matrice de dominance NxN
  - Front de Pareto (rang 1)
  - Rangs de Pareto successifs (Pareto layering)
  - Distance de crowding (diversité du front)
  - Indicateurs d'aide à la décision
"""

from typing import List, Dict, Tuple, Any
import math


# ─────────────────────────────────────────────
#  1. Dominance élémentaire
# ─────────────────────────────────────────────

def check_dominance(sol_a: dict, sol_b: dict, criteria_config: dict) -> bool:
    """
    Retourne True si la solution A domine la solution B.

    A domine B ssi :
      • A est au moins aussi bonne que B sur TOUS les critères
      • A est strictement meilleure que B sur AU MOINS UN critère
    """
    better_in_at_least_one = False

    for crit, config in criteria_config.items():
        val_a = sol_a["metrics"].get(crit, 0)
        val_b = sol_b["metrics"].get(crit, 0)

        if config["type"] == "min":
            if val_a > val_b:
                return False          # A est pire → A ne domine pas B
            if val_a < val_b:
                better_in_at_least_one = True
        else:  # "max"
            if val_a < val_b:
                return False
            if val_a > val_b:
                better_in_at_least_one = True

    return better_in_at_least_one


# ─────────────────────────────────────────────
#  2. Matrice de dominance complète
# ─────────────────────────────────────────────

def build_dominance_matrix(
    solutions: List[dict],
    criteria_config: dict
) -> Dict[str, Any]:
    """
    Construit la matrice de dominance NxN.

    dominance_matrix[i][j] = True  ←→  solution i domine solution j

    Retourne :
    {
        "matrix"          : List[List[bool]]   (NxN)
        "solution_ids"    : List[str]
        "solution_names"  : List[str]
        "dominance_counts": {id: int}  — nb de solutions dominées par i
        "dominated_by"    : {id: int}  — nb de solutions qui dominent i
        "pareto_ranks"    : {id: int}  — rang de Pareto (1 = non-dominé)
        "pareto_layers"   : List[List[str]]  — couches successives
    }
    """
    n = len(solutions)
    ids   = [s["id"]   for s in solutions]
    names = [s["name"] for s in solutions]

    # Matrice booléenne
    matrix = [[False] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                matrix[i][j] = check_dominance(solutions[i], solutions[j], criteria_config)

    # Comptes
    dominance_counts = {ids[i]: sum(matrix[i])    for i in range(n)}
    dominated_by     = {ids[i]: sum(matrix[j][i] for j in range(n)) for i in range(n)}

    # Rangs de Pareto (Pareto layering / NSGA-II style)
    pareto_ranks, pareto_layers = _compute_pareto_layers(solutions, criteria_config, ids)

    return {
        "matrix"          : matrix,
        "solution_ids"    : ids,
        "solution_names"  : names,
        "dominance_counts": dominance_counts,
        "dominated_by"    : dominated_by,
        "pareto_ranks"    : pareto_ranks,
        "pareto_layers"   : pareto_layers,
    }


# ─────────────────────────────────────────────
#  3. Pareto Layering (rangs successifs)
# ─────────────────────────────────────────────

def _compute_pareto_layers(
    solutions: List[dict],
    criteria_config: dict,
    ids: List[str]
) -> Tuple[Dict[str, int], List[List[str]]]:
    """
    Algorithme de stratification de Pareto (inspiré NSGA-II) :
      - Rang 1 : solutions non-dominées dans l'ensemble complet
      - Rang 2 : non-dominées après retrait du rang 1
      - …
    """
    remaining = list(range(len(solutions)))
    ranks: Dict[str, int] = {}
    layers: List[List[str]] = []
    rank = 1

    while remaining:
        # Trouver les non-dominés parmi 'remaining'
        current_layer = []
        for i in remaining:
            dominated = False
            for j in remaining:
                if i != j and check_dominance(solutions[j], solutions[i], criteria_config):
                    dominated = True
                    break
            if not dominated:
                current_layer.append(i)

        layer_ids = [ids[i] for i in current_layer]
        layers.append(layer_ids)
        for i in current_layer:
            ranks[ids[i]] = rank

        remaining = [i for i in remaining if i not in current_layer]
        rank += 1

    return ranks, layers


# ─────────────────────────────────────────────
#  4. Distance de crowding
# ─────────────────────────────────────────────

def compute_crowding_distance(
    solutions: List[dict],
    criteria_config: dict
) -> Dict[str, float]:
    """
    Calcule la distance de crowding pour chaque solution du front de Pareto.
    Une grande distance → solution isolée → meilleure diversité.
    Les solutions extrêmes reçoivent la distance ∞ (représentée par 1e9).
    """
    n = len(solutions)
    if n == 0:
        return {}

    distances = {s["id"]: 0.0 for s in solutions}

    for crit, config in criteria_config.items():
        vals = [(s["id"], s["metrics"].get(crit, 0)) for s in solutions]
        vals.sort(key=lambda x: x[1])

        min_val = vals[0][1]
        max_val = vals[-1][1]
        spread  = max_val - min_val if max_val != min_val else 1e-9

        # Extrêmes → distance infinie
        distances[vals[0][0]]  = 1e9
        distances[vals[-1][0]] = 1e9

        for k in range(1, n - 1):
            distances[vals[k][0]] += (vals[k + 1][1] - vals[k - 1][1]) / spread

    return distances


# ─────────────────────────────────────────────
#  5. Front de Pareto (rang 1 uniquement)
# ─────────────────────────────────────────────

def get_pareto_front(
    solutions: List[dict],
    criteria_config: dict
) -> List[int]:
    """Retourne les indices des solutions non-dominées (rang 1)."""
    pareto_indices = []
    for i, sol_a in enumerate(solutions):
        is_dominated = any(
            check_dominance(solutions[j], sol_a, criteria_config)
            for j in range(len(solutions)) if j != i
        )
        if not is_dominated:
            pareto_indices.append(i)
    return pareto_indices


# ─────────────────────────────────────────────
#  6. Enrichissement des solutions
# ─────────────────────────────────────────────

def enrich_solutions(
    solutions: List[dict],
    dominance_data: Dict[str, Any]
) -> List[dict]:
    """
    Ajoute à chaque solution :
      - is_pareto        : appartient au rang 1
      - pareto_rank      : rang de Pareto
      - dominance_score  : nb de solutions dominées
      - dominated_by_count : nb de solutions qui le dominent
      - crowding_distance : diversité au sein du front
    """
    for sol in solutions:
        sid = sol["id"]
        sol["pareto_rank"]        = dominance_data["pareto_ranks"].get(sid, 999)
        sol["is_pareto"]          = sol["pareto_rank"] == 1
        sol["dominance_score"]    = dominance_data["dominance_counts"].get(sid, 0)
        sol["dominated_by_count"] = dominance_data["dominated_by"].get(sid, 0)
    return solutions
from pydantic import BaseModel
from typing import List, Dict, Optional, Any

class CriterionConfig(BaseModel):
    type: str           # "min" ou "max"
    weight: float = 1.0
    label: str = ""
    unit: str = ""

class TransportSolution(BaseModel):
    id: str
    name: str
    metrics: Dict[str, float]
    is_pareto: bool = False
    dominance_score: int = 0         # Nombre de solutions dominées
    dominated_by_count: int = 0      # Nombre de solutions qui le dominent
    pareto_rank: Optional[int] = None
    global_score_saw: Optional[float] = None
    global_score_topsis: Optional[float] = None
    crowding_distance: Optional[float] = None

class DominanceMatrix(BaseModel):
    """
    Matrice carrée NxN : dominance_matrix[i][j] = True si solution i domine solution j
    """
    solution_ids: List[str]
    solution_names: List[str]
    matrix: List[List[bool]]
    pareto_ranks: Dict[str, int]     # id -> rang Pareto
    dominance_counts: Dict[str, int] # id -> nb de solutions dominées
    dominated_by: Dict[str, int]     # id -> nb de solutions qui le dominent

class ParetoFrontResult(BaseModel):
    all_solutions: List[Dict[str, Any]]
    pareto_front: List[Dict[str, Any]]
    dominance_matrix: DominanceMatrix
    pareto_layers: List[List[str]]   # Rangs de Pareto successifs (couches)
    criteria_config: Dict[str, Any]
    summary: Dict[str, Any]

class WeightRequest(BaseModel):
    weights: Dict[str, float]
    iterations: int = 100
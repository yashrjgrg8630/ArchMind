from pydantic import BaseModel
from typing import Literal

DEBT_FORMULA_WEIGHTS = {
    "coupling":  0.30,
    "churn":     0.25,
    "size_drift": 0.25,
    "defect":    0.20,
}

class DebtComponents(BaseModel):
    coupling_score: float
    churn_rate: float
    size_drift: float
    defect_density: float
    git_available: bool

class ServiceDebtScore(BaseModel):
    service_id: str
    service_name: str
    debt_score: float                          # 0.0–1.0, always
    severity: Literal["critical", "warning", "healthy"]
    components: DebtComponents
    confidence_score: float                    # lower if git unavailable

class ServiceMetrics(BaseModel):
    service_id: str
    service_name: str
    language: str | None
    fan_in: int
    fan_out: int
    dep_count: int
    file_paths: list[str]
    raw_coupling: int

class DebtScorer:
    def __init__(self, churn_analyzer, size_drift_analyzer, defect_analyzer):
        self.churn_analyzer = churn_analyzer
        self.size_drift_analyzer = size_drift_analyzer
        self.defect_analyzer = defect_analyzer

    async def score_service(
        self,
        service: ServiceMetrics,
        workspace_path: str,
        max_coupling_in_graph: int
    ) -> ServiceDebtScore:
        # 1. Coupling
        if max_coupling_in_graph == 0:
            coupling_score = 0.0
        else:
            coupling_score = min(service.raw_coupling / max_coupling_in_graph, 1.0)
            
        # 2. Git metrics
        churn = self.churn_analyzer.analyze(service.file_paths, workspace_path)
        drift = self.size_drift_analyzer.analyze(service.file_paths, workspace_path)
        defect = self.defect_analyzer.analyze(service.file_paths, workspace_path)
        
        # 3. Debt formula
        debt_score = (
            (coupling_score * DEBT_FORMULA_WEIGHTS["coupling"]) +
            (churn.churn_rate * DEBT_FORMULA_WEIGHTS["churn"]) +
            (drift.size_drift * DEBT_FORMULA_WEIGHTS["size_drift"]) +
            (defect.defect_density * DEBT_FORMULA_WEIGHTS["defect"])
        )
        
        # 4. Cap at 1.0
        debt_score = min(debt_score, 1.0)
        
        # 5. Severity
        if debt_score >= 0.7:
            severity = "critical"
        elif debt_score >= 0.4:
            severity = "warning"
        else:
            severity = "healthy"
            
        git_available = churn.git_available
        confidence_score = 1.0 if git_available else 0.5
        
        components = DebtComponents(
            coupling_score=coupling_score,
            churn_rate=churn.churn_rate,
            size_drift=drift.size_drift,
            defect_density=defect.defect_density,
            git_available=git_available
        )
        
        return ServiceDebtScore(
            service_id=service.service_id,
            service_name=service.service_name,
            debt_score=debt_score,
            severity=severity,
            components=components,
            confidence_score=confidence_score
        )

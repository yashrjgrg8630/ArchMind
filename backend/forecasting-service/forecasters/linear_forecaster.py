from pydantic import BaseModel
from typing import Literal
from datetime import datetime
import numpy as np
from sklearn.linear_model import LinearRegression

class ForecastResult(BaseModel):
    service_name: str
    current_score: float
    predictions: dict[int, float]     # { 30: 0.65, 60: 0.71, 90: 0.78 }
    trend: Literal["increasing", "decreasing", "stable"]
    # increasing: slope > 0.001/day, decreasing: < -0.001/day, stable: rest
    confidence_score: float           # R² value, 0.0 if < 2 data points
    data_points_used: int

class LinearForecaster:
    def forecast(
        self,
        service_name: str,
        historical_scores: list[tuple[datetime, float]],
        horizons_days: list[int] = [30, 60, 90]
    ) -> ForecastResult:
        if not historical_scores:
            # Handle no data gracefully
            return ForecastResult(
                service_name=service_name,
                current_score=0.0,
                predictions={h: 0.0 for h in horizons_days},
                trend="stable",
                confidence_score=0.0,
                data_points_used=0
            )

        # Sort by timestamp
        historical_scores = sorted(historical_scores, key=lambda x: x[0])
        current_score = historical_scores[-1][1]

        if len(historical_scores) < 2:
            return ForecastResult(
                service_name=service_name,
                current_score=current_score,
                predictions={h: current_score for h in horizons_days},
                trend="stable",
                confidence_score=0.0,
                data_points_used=len(historical_scores)
            )

        # Prepare data for regression
        base_time = historical_scores[0][0]
        X = np.array([(ts - base_time).total_seconds() / (24 * 3600) for ts, _ in historical_scores]).reshape(-1, 1)
        y = np.array([score for _, score in historical_scores])

        # Ensure we have variability in X to fit
        if len(np.unique(X)) < 2:
            return ForecastResult(
                service_name=service_name,
                current_score=current_score,
                predictions={h: current_score for h in horizons_days},
                trend="stable",
                confidence_score=0.0,
                data_points_used=len(historical_scores)
            )

        model = LinearRegression()
        model.fit(X, y)
        r2_score = model.score(X, y)

        slope = model.coef_[0]
        
        # Determine trend
        if slope > 0.001:
            trend = "increasing"
        elif slope < -0.001:
            trend = "decreasing"
        else:
            trend = "stable"

        # Predict for horizons
        predictions = {}
        last_day = X[-1][0]
        for horizon in horizons_days:
            pred_day = last_day + horizon
            pred_score = model.predict(np.array([[pred_day]]))[0]
            # Clamp value
            pred_score = min(max(pred_score, 0.0), 1.0)
            predictions[horizon] = pred_score

        return ForecastResult(
            service_name=service_name,
            current_score=current_score,
            predictions=predictions,
            trend=trend,
            confidence_score=max(r2_score, 0.0),
            data_points_used=len(historical_scores)
        )

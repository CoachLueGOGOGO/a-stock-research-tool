from __future__ import annotations

import pandas as pd
import json

from data.database import initialize_database, read_table
from services.data_update_service import DataUpdateService
from services.screening_service import ScreeningService


def test_sample_data_can_run_screening(tmp_path) -> None:
    db_path = tmp_path / "screening.db"
    _prepare_sample_db(db_path)
    result = ScreeningService(database_path=db_path).run("20240131", top_n=2)
    assert result["status"] == "success"
    assert result["eligible_count"] >= 1
    assert result["selected_count"] >= 1
    assert {"fundamental_score", "valuation_score", "trend_score", "risk_score", "total_score"}.issubset(result["results"].columns)


def test_strategy_runs_and_screening_results_are_written(tmp_path) -> None:
    db_path = tmp_path / "screening.db"
    _prepare_sample_db(db_path)
    result = ScreeningService(database_path=db_path).run("20240131", top_n=2)
    runs = read_table("strategy_runs", db_path)
    screening_results = read_table("screening_results", db_path)
    assert result["run_id"] in runs["run_id"].tolist()
    assert result["run_id"] in screening_results["run_id"].tolist()
    row = screening_results.loc[screening_results["run_id"] == result["run_id"]].iloc[0]
    assert "why_included" in json.loads(row["reason_json"])
    assert "need_attention" in json.loads(row["risk_json"])


def test_repeat_run_generates_different_run_ids(tmp_path) -> None:
    db_path = tmp_path / "screening.db"
    _prepare_sample_db(db_path)
    service = ScreeningService(database_path=db_path)
    first = service.run("20240131", top_n=2)
    second = service.run("20240131", top_n=2)
    assert first["run_id"] != second["run_id"]


def test_no_tushare_token_does_not_affect_sample_screening(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("TUSHARE_TOKEN", raising=False)
    db_path = tmp_path / "screening.db"
    _prepare_sample_db(db_path)
    result = ScreeningService(database_path=db_path).run("20240131", top_n=2)
    assert isinstance(result["results"], pd.DataFrame)


def test_screening_results_include_reason_and_risk_json(tmp_path) -> None:
    db_path = tmp_path / "screening.db"
    _prepare_sample_db(db_path)
    result = ScreeningService(database_path=db_path).run("20240131", top_n=2)
    assert {"reason_json", "risk_json"}.issubset(result["results"].columns)
    json.loads(result["results"].iloc[0]["reason_json"])
    json.loads(result["results"].iloc[0]["risk_json"])


def _prepare_sample_db(db_path) -> None:
    initialize_database(db_path)
    DataUpdateService(database_path=db_path).update(mode="sample")

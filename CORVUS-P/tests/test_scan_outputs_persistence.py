# -*- coding: utf-8 -*-
"""Regression test: in-place updates to Scan.tool_outputs persist across commits."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db.database import Base
from backend.db.models import Scan


def test_tool_outputs_in_place_update_persists():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        scan = Scan(id="scan-tool-outputs", target="https://example.test", mode="core", user_id=None)
        db.add(scan)
        db.commit()

        # Simulate orchestrator phases: mutate the JSON dict in place, then commit.
        scan.tool_outputs["Automated Vulnerability Scan"] = {"status": "ok"}
        db.commit()
        scan.tool_outputs["DOM Validation (Playwright)"] = {"executed_count": 2}
        db.commit()

        # Simulate a later reload (new session) to verify the DB row kept all keys.
        db.close()
        db = Session()
        reloaded = db.query(Scan).filter(Scan.id == "scan-tool-outputs").first()
        assert reloaded.tool_outputs == {
            "Automated Vulnerability Scan": {"status": "ok"},
            "DOM Validation (Playwright)": {"executed_count": 2},
        }
    finally:
        db.close()
        engine.dispose()

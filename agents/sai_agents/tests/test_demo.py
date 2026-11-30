"""Smoke test for the sai-demo user-demo runner.

The demo boots an in-process ingest server, submits real HTTP traffic, runs
the KafCade cascade + OrchestratorTeam, and reads /trajectory. If any of those
paths regress, the demo (which is the fastest way for a new user to see the
suite work) breaks silently. This test guards against that.
"""

from __future__ import annotations

import asyncio

from sai_agents.demo import _DEMO_TRAJECTORY_ROOT, _run_demo


def test_demo_end_to_end():
    summary = asyncio.run(_run_demo(_DEMO_TRAJECTORY_ROOT))

    # 4 sample leads: 3 accepted, 1 blacklisted (jailbreak).
    assert summary["ingest"]["accepted"] == 3
    assert summary["ingest"]["rejected"] == 1

    # The KafCade cascade must collect and publish at least a handful of deals
    # from the bundled RRSS dataset.
    assert summary["deals"]["collected"] >= 10
    assert summary["deals"]["published"] == summary["deals"]["collected"]

    # Orchestrator fires the full team.
    assert len(summary["team"]["results"]) >= 5
    assert summary["team"]["team_fitness"]["score"] > 0.0

    # Trajectory flywheel: at least the ingest genome + one deal genome persist.
    traj = summary["trajectory"]
    assert traj["enabled"] is True
    assert traj["total_appended"] >= summary["ingest"]["accepted"] + summary["deals"]["published"]
    assert "lead_bridge" in traj["genomes"]
    assert "deal_sourcing" in traj["genomes"]
    assert traj["breaker_state"] == "closed"

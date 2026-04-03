"""
Phase 5 — Integration & Pipeline.

Public API
----------
from phase5_integration.config   import PipelineConfig
from phase5_integration.pipeline import PipelineResult, run_pipeline
"""

from phase5_integration.config import PipelineConfig
from phase5_integration.pipeline import PipelineResult, run_pipeline

__all__ = ["PipelineConfig", "PipelineResult", "run_pipeline"]

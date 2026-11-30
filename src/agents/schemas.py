"""Pydantic v2 structured schemas for BioTwin AI agents."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EvidenceReference(BaseModel):
    title: str = Field(..., description="Publicly known educational guideline or internal data source")
    source_type: str = Field(default="Educational Guidance")
    url_or_ref: str = Field(default="Preventive Wellness Knowledge Base")
    evidence_level: str = Field(default="General Wellness")


class AgentOutput(BaseModel):
    agent_name: str
    key_observations: list[str] = Field(default_factory=list)
    interpretation: str
    uncertainty_note: str
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)


class SafetyReview(BaseModel):
    approved: bool = True
    risk_flags: list[str] = Field(default_factory=list)
    redacted_or_adjusted_note: str = ""
    safety_disclaimer: str


class OrchestratedResponse(BaseModel):
    question: str
    agents_invoked: list[str]
    executive_summary: str
    agent_outputs: list[AgentOutput]
    actionable_wellness_steps: list[str] = Field(default_factory=list)
    evidence_sources: list[EvidenceReference] = Field(default_factory=list)
    uncertainty_summary: str
    safety_review: SafetyReview
    used_live_gemini: bool = False

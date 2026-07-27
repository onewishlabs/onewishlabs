# Multi-Turn Multi-Agent Intelligence Architecture

## 1. Scope
This document defines the architecture for deterministic, weighted intelligence generation used to build digital twin profiles and pre-meeting strategic outputs.

## 2. Architecture Layers

1) **Ontology Layer**
- Canonical entity and relationship classes
- Field taxonomy and layer classification

2) **Evidence Layer**
- Source ingestion
- Citation attachment
- Verification states
- Contradiction tracking

3) **Scoring Layer**
- Confidence scoring
- Source quality scoring
- Strategic relevance scoring
- Weighted composite scoring

4) **Agent Orchestration Layer**
- Specialized agents by function
- Multi-turn pass controller
- Expansion policy and depth limits

5) **Synthesis Layer**
- Digital twin profile compiler
- Meeting brief generator
- Network graph summarizer
- Opportunity/risk summarizer

6) **Output Layer**
- Structured profile payloads
- Human-readable briefs
- Confidence dashboards

## 3. Agent Roles
- Identity Resolution Agent
- People Research Agent
- Company Research Agent
- Network Expansion Agent
- Social Pattern Agent
- Technical Footprint Agent
- Credibility Verification Agent
- Contradiction Detection Agent
- Synthesis Agent
- Meeting Brief Agent

## 4. Multi-Turn Orchestration Flow

### Pass 1 — Core Fact Harvest
Collect high-confidence baseline facts for target entities.

### Pass 2 — Ambiguity Resolution
Resolve alias, identity, and role conflicts; downgrade low-trust claims.

### Pass 3 — Lateral Expansion
Expand to adjacent entities (people/orgs/projects/communities) with relevance gating.

### Pass 4 — Gap Fill + Verification
Target unknowns, stale fields, and contradictions; increase verification depth.

### Pass 5 — Synthesis + Recommendation
Generate outputs and a ranked next-best-question set for human follow-up.

## 5. Deterministic Controls
- Field-level citations required
- Direct vs inferred tagging required
- Verification state required
- Timestamp required (source publication timestamp and collection timestamp; verification timestamp when applicable)
- Weight set version required for composite scoring

## 6. Expansion Policy
Expand beyond primary target using controlled adjacency:
- repeated collaborator edges
- organizational proximity
- topic overlap
- event co-occurrence
- influence signals

Enforce limits by:
- max hop depth
- min relevance threshold (defined by active weight set policy; default suggested baseline: 0.60)
- source quality floor
- contradiction ceiling

## 7. Scoring Framework

For each field, compute:
- confidence
- strategic relevance
- freshness
- authority-adjusted reliability

Composite score is used for:
- prioritizing analyst attention
- selecting meeting talking points
- ranking follow-up questions

## 8. Output Specifications

### Digital Twin Profile
- canonical identity
- weighted attributes
- inferred traits
- unresolved unknowns
- contradiction ledger

### Customer Pre-Meeting Brief
- current priorities hypothesis
- likely goals and objections
- relationship pathways
- tactical recommendations

### Stakeholder Map
- core and adjacent actors
- relationship strengths
- influence clusters

### Opportunity-Risk Summary
- opportunities ranked by weighted confidence
- risks ranked by impact and uncertainty

### Confidence Dashboard
- coverage by ontology class
- stale vs fresh evidence
- verification distribution

## 9. Governance
- Keep scoring policy versioned
- Preserve provenance for every field
- Keep unresolved contradictions visible
- Treat this repository as source-of-truth specification

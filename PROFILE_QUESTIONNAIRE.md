# Deterministic Intelligence Intake Schema

Use this as the canonical intake and research specification for building weighted digital twin profiles.

## 1) Entity Scope

### Target Entity
- [ ] Entity type: Person / Organization / Team / Project / Product / Event / Place
- [ ] Canonical name
- [ ] Known aliases
- [ ] Primary identifier(s)
- [ ] Region / operating geography

### Adjacent Entity Expansion
- [ ] Direct collaborators
- [ ] Coworkers / leadership
- [ ] Founders / investors / advisors
- [ ] Communities and recurring groups
- [ ] Related organizations
- [ ] Repeatedly mentioned tools, places, and topics

## 2) Top-Level Ontology Classes

Track findings under one or more of these classes:
- [ ] Person
- [ ] Organization
- [ ] Team
- [ ] Role
- [ ] Project
- [ ] Product
- [ ] Technology
- [ ] Skill
- [ ] Relationship
- [ ] Event
- [ ] Place
- [ ] Content Artifact
- [ ] Social Account
- [ ] Community
- [ ] Signal
- [ ] Intent
- [ ] Risk
- [ ] Opportunity

## 3) Deterministic Field Template (Apply to Every Data Point)

- [ ] Field ID
- [ ] Ontology class
- [ ] Field name
- [ ] Field value
- [ ] Value type: categorical / numeric / free text / timestamp / boolean / relation
- [ ] Source type: self-declared / public artifact / third-party reference / inferred
- [ ] Source URI or citation
- [ ] Source quality score (0-1)
- [ ] Confidence score (0-1)
- [ ] Strategic relevance score (0-1)
- [ ] Freshness timestamp
- [ ] Verification status: unverified / partially verified / verified / contradicted
- [ ] Direct vs inferred
- [ ] Entity scope
- [ ] Relationship scope
- [ ] Contradiction flag
- [ ] Follow-up question

## 4) Data Layers

Classify every field into one layer:
- [ ] Canonical core field
- [ ] Expandable research prompt
- [ ] Derived inference field

Classify every value status:
- [ ] Self-declared
- [ ] Observed
- [ ] Inferred
- [ ] Verified
- [ ] Unresolved

## 5) Research Dimensions

### Identity & Role
- [ ] Current role and function
- [ ] Decision authority
- [ ] Influence surface
- [ ] Career trajectory

### Technical & Capability
- [ ] Technology stack footprint
- [ ] AI/ML/robotics maturity indicators
- [ ] Build vs buy signals
- [ ] Hiring signals for technical priorities

### Organization & Commercial Context
- [ ] Business model signals
- [ ] Strategic initiatives
- [ ] Procurement posture
- [ ] Constraints and risk posture

### Network & Relationship Graph
- [ ] Frequent collaborators
- [ ] Connection clusters
- [ ] Cross-org bridges
- [ ] Trust markers and credibility references

### Behavioral & Media Patterns
- [ ] Posting cadence
- [ ] Topic concentration
- [ ] Sentiment trend
- [ ] Priority shifts over time
- [ ] Engagement asymmetry

### Intent, Pain, and Opportunity
- [ ] Likely goals
- [ ] Likely pain points
- [ ] Trigger events
- [ ] Objection patterns
- [ ] Opportunity hypotheses

## 6) Weighting Model

Score each field on:
- [ ] Meeting relevance
- [ ] Commercial relevance
- [ ] Technical relevance
- [ ] Relationship proximity
- [ ] Recency
- [ ] Source authority
- [ ] Behavioral consistency
- [ ] Uniqueness
- [ ] Predictive value

Optional weighted composite:
- [ ] Composite = Sum(weight_i * score_i) across all active scoring dimensions in this model
- [ ] Weight set version ID

## 7) Multi-Agent Prompt Bank (Role-Based)

### Identity Resolution Agent
- [ ] Resolve canonical identity and aliases
- [ ] Disambiguate conflicting profiles

### People Research Agent
- [ ] Enrich career, role, priorities, and public artifacts

### Company Research Agent
- [ ] Enrich organization strategy, products, and initiatives

### Network Expansion Agent
- [ ] Expand to adjacent entities with relevance controls

### Social Pattern Agent
- [ ] Identify behavior and signal trends over time

### Technical Footprint Agent
- [ ] Identify tools, architecture preferences, and technical constraints

### Credibility Verification Agent
- [ ] Validate claims across independent sources

### Contradiction Detection Agent
- [ ] Flag conflicting claims and confidence impact

### Synthesis Agent
- [ ] Build unified profile narrative from weighted facts

### Meeting Brief Agent
- [ ] Produce pre-meeting brief and next-best questions

## 8) Multi-Turn Orchestration Stages

- [ ] Pass 1: gather high-confidence obvious facts
- [ ] Pass 2: resolve ambiguity and identity conflicts
- [ ] Pass 3: expand laterally to adjacent entities
- [ ] Pass 4: fill evidence gaps and verify weak claims
- [ ] Pass 5: synthesize outputs and recommended follow-ups

## 9) Output Contracts

### A) Digital Twin Profile
- [ ] Canonical summary
- [ ] Key attributes and relationships
- [ ] Confidence distribution

### B) Customer Pre-Meeting Brief
- [ ] Who they are
- [ ] What they likely care about now
- [ ] Strategic talking points
- [ ] Risks and objections
- [ ] Recommended next questions

### C) Stakeholder / Network Map
- [ ] Core nodes
- [ ] Relationship strengths
- [ ] Influence clusters

### D) Opportunity-Risk Summary
- [ ] Top opportunities
- [ ] Top risks
- [ ] Evidence quality notes

### E) Confidence Dashboard
- [ ] Coverage by ontology class
- [ ] High-risk unknowns
- [ ] Contradiction count
- [ ] Freshness profile

## 10) Intake Submission Rules

- [ ] Prefer verifiable claims over unverifiable narrative
- [ ] Keep citations attached at field level
- [ ] Mark unknowns explicitly
- [ ] Record contradictions instead of forcing resolution
- [ ] Preserve source timestamps for temporal analysis
- [ ] Distinguish direct evidence from inference at all times

## 11) Operational Notes

- This document is the canonical intake/research schema, not a biography template; it is intended for structured evidence capture and scoring, not narrative storytelling.
- Fields can be expanded by domain, but the deterministic field template is mandatory.
- Weight sets should be versioned for repeatability and auditability.

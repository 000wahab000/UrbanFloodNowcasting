# New Agent Onboarding & Navigation Guide

WELCOME, AI AGENT. READ THIS FILE BEFORE TOUCHING ANY CODE IN THIS REPOSITORY.

---

## 1. WHERE TO GO (NAVIGATION MAP)

Follow this exact order of reading when you enter this project:

1. **FIRST STOP:** Read `.agents/AGENTS.md`
   - Contains persona, lazy developer ladder, hard rules, non-negotiables, and known fuck-ups.
2. **SECOND STOP:** Read `.agents/ROADMAP.md`
   - Contains the 7-phase build order and explicit numbered task checklists with `[ ]` / `[x]`.
   - Find the current active phase and the first unchecked `[ ]` task.
3. **THIRD STOP:** Read context docs for the phase you are working on:
   - System Architecture & File Layout: `.agents/architecture.md`
   - Flood Simulation Math & Assumptions: `.agents/simulation.md`
   - SIH Demo Presentation Script: `.agents/demo.md`
   - Model Funk-ups & Solved Issues Log: `.agents/model_funk_ups.md`

---

## 2. AGENT OPERATIONAL RULES

- **Never jump ahead in phases.** Complete tasks strictly in order as specified in `ROADMAP.md`.
- **Verify every change.** Run tests or check server endpoints after every task.
- **Mark progress.** Update `[ ]` to `[x]` in `ROADMAP.md` after completing each task.
- **Log fuck-ups.** If you encounter a new build/runtime error and fix it, log the symptom, root cause, and fix in Section 11 of `.agents/AGENTS.md`.

---

## 3. PROJECT QUICK COMMANDS

- **Backend Server:** `cd backend && python -m uvicorn main:app --host 127.0.0.1 --port 8000`
- **Frontend Server:** `cd frontend && npm run dev`
- **Backend Health Check:** `http://localhost:8000/health`
- **Frontend URL:** `http://localhost:5173`

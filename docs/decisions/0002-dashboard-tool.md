# 0002: Dashboard tool choice

## Decision

The dashboard is built with Streamlit, structured as `app/main.py` plus one file per
tab under `app/tabs/`.

## Context

The goal is a product Allison can interact with: a toggle between engine versions,
a simulator where she enters a quality value and sees a prediction, and a memo rendered
alongside the numbers. A static report cannot do this.

## Why not Jupyter

Jupyter requires running cells in order. A non-technical user (or an interviewer)
should not have to do that. Streamlit runs as a web app with one command and needs
no cell execution.

## Why not a static HTML export

No interactivity. The corrected/legacy toggle and the simulator input both require
a live app.

## Why one file per tab

Each tab is a self-contained Python module. Adding a future tab (AI agent, RDF) is
one new file plus one import and one line in `main.py`. Nothing else changes.

## Assumption

The app runs locally for the interview. No hosting is required now.

## What changes if hosting is needed

Streamlit can be deployed to Streamlit Cloud or containerised with Docker with no
changes to the app code. The only addition is a deployment config file.

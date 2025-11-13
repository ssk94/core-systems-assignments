# Core Systems Assignment

This project has two parts:

- Story 1: A small replay example that always gives the same result for the same input.
- Story 2: A simple submission API that avoids duplicate entries.

The code is kept short and easy to follow.


# How to run

# Install packages

pip install -r requirements.txt

# Start the server

Server runs at:

http://127.0.0.1:8000

# Endpoints

# 1. GET /replay  
Replays a small event list in a fixed order and returns:

- final balances  
- checksum (same result every time for same input)

# 2. POST /submit  
Behavior:
- First time a 'submission_id' is sent - accepted
- Next time same 'submission_id' is sent - duplicate

This prevents duplicate entries and makes the request safe to retry.


# Simple concurrency test

Run:

python concurrency_test.py

You will see:
- One request = accepted  
- All others = duplicate

# Files

- 'app.py'
- 'story1_incident_report.md'
- 'story2_rca.md'
- 'concurrency_test.py'
- 'requirements.txt'
- '.gitignore'
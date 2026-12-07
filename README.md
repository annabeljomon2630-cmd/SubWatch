# SubWatch: Subscription Tracker

Introduction to Python Programming | CA4 Python Application Project
Annabel Jomon | 26030321004
SubWatch helps a university student keep track of subscriptions. The student
enters each subscription, sees which ones renew soon, and checks the monthly
total against a budget. Profiles are saved to a JSON file and can be reopened.

## Files
- `subwatch_app.py` : final application (Gradio screen, classes, JSON save and load)
- `subwatch.py` : Phase 2 logic and tests (prints PASS or FAIL for each test)
- `subwatch.ipynb` : notebook version of the Phase 2 tests
- `S101.json` : sample saved profile (Aisha)
- Screenshots : invalid price error, profile saved, record loaded after restart

## Required packages
- Python 3.10 or later
- gradio

## How to launch the app
1. Install Gradio: `pip install gradio`
2. Open a terminal in the folder that contains `subwatch_app.py`
3. Run: `python subwatch_app.py` (on Windows you can also use `py subwatch_app.py`)
4. Open the address shown in the terminal, usually http://127.0.0.1:7860

The app was demonstrated in Google Colab: paste the contents of
`subwatch_app.py` into a cell and run it.

## How to open a saved record
1. Start the app.
2. Type the student ID (for example `S101`) in the Student ID box.
3. Click **Load profile**. The saved subscriptions appear in the table.
4. Click **Show summary** to see the total and budget status.

Saved profiles are stored as `saved_profiles/<student ID>.json`.

## How to run the tests
Run `python subwatch.py`. It prints each test with the expected result,
the actual result and PASS or FAIL.

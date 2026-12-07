"""Convenience entry point: python3 run.py (same as flask --app app run)."""
from app import app

if __name__ == "__main__":
    app.run(debug=True)

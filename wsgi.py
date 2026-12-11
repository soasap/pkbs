"""Starts PKBS.  Laptop: python wsgi.py   Render: gunicorn wsgi:app"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=False, port=5000)

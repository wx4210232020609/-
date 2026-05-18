"""HTTP version of the app for tunnel exposure (port 5001).
The tunnel (serveo/ngrok) handles HTTPS, so Flask runs plain HTTP.
Run alongside the main HTTPS app (port 5000) used by the mini program.
"""
from app import create_app

app = create_app()
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.run(host='0.0.0.0', port=5001, debug=False)

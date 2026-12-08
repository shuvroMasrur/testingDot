# Deploying the web demo
Use a dedicated Python 3.11+ WSGI/Passenger app on hros.flyntox.com. Keep the app source in a non-public app root and let the hosting panel map the domain to the WSGI app. Set the entry point to `application` in `passenger_wsgi.py`. Install the dependencies in `requirements.txt` in the hosting app environment.

Keep HTTPS on. Do not put API keys, demo passwords, backups, or dotfiles in the document root or repository. Configure `GEMINI_API_KEY` and a unique high-entropy `HROS_DEMO_PASSWORD` (16–128 characters) as private app environment variables. `HROS_DEMO_ORIGIN` defaults to https://hros.flyntox.com. Restart the app after changing its environment. Set usage controls on the Google project before exposing live mode. Use the sample only until the host has been checked. Do not publish or share the access password publicly.

Acceptance: verify HTTPS, load the public sample, confirm a bad password produces no Google request, then run one password-protected fictional test against Gemini. An offline result is never proof that Google was called.

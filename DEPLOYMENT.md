# Deploy to hros.flyntox.com

Register a dedicated cPanel Node.js application with its own non-public application root, on the `hros.flyntox.com` domain. Use Node 20 or a newer supported version and set the startup file to `start.js`. Install app dependencies from `package.json`. The app listens on the host-provided port (or port 3000 if no port is supplied). Do not share a document root with Health OS or other sites.

Use HTTPS. Configure `GEMINI_API_KEY` and a unique random `HROS_DEMO_PASSWORD` (16–128 characters) only as private server environment variables. Set `HROS_DEMO_ORIGIN=https://hros.flyntox.com` if needed; it already defaults to this value. Never commit these values or place them in a public directory. Set appropriate usage controls in the Google project. Restart the app after setting its variables. Without both settings live mode is disabled; the sample is still available and labeled offline.

Verify the HTTPS page, try a sample, verify bad access returns 403, then run one authorized live call with a fictional text. The local HTTP tests use a mock and cannot confirm Google API or hosting access.

# Gemini Decisions: retail enquiry routing

A Node.js web demo that suggests a queue for a fictional retail enquiry using Google's `gemini-decision-1`. It never sends a message or automatically routes a result. The 0.80 confidence threshold is illustrative. The offline example is explicitly labeled and does not call the model.

- Hosting and server-side setup: [deployment guide](DEPLOYMENT.md).
- Google integration: [official JavaScript example](https://github.com/google-gemini/gemini-skills/blob/main/skills/gemini-api-dev/SKILL.md#decisions-api).
- Development checks: `npm test` (uses mock model responses, does not require a key).

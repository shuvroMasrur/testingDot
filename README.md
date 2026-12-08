# Gemini Decisions: retail enquiry routing

A small Python project for Google's Gemini Decisions API (`gemini-decision-1`). It suggests one queue for a **made-up** retail software enquiry: demo, implementation, support, or manual review. Low confidence or an invalid result falls back to manual review. The 0.80 threshold is illustrative, not validated for production. Nothing routes, sends, or stores an enquiry automatically.

## Run the offline demo

Requires Python 3.11+. No key, packages, or internet required. This shows a fixed example, not a model response.

```sh
python3 decision_demo.py --demo
python3 -m unittest -v
```

## Try a live call

Make a [Gemini API key in Google AI Studio](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY` privately in your local shell. Do not commit or share it. Live mode sends the enquiry text to Google and may incur API usage charges. Use fictional text only.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python decision_demo.py --live
```

Live integration follows the [official Google Decisions API codelab](https://codelabs.developers.google.com/getting-started-with-gemini-decisions-api). The unit tests use a fake client; passing them does not confirm live API access.

For the hosted browser version, see the [deployment guide](DEPLOYMENT.md).

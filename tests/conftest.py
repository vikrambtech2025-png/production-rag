import os

# data_loader instantiates an OpenAI client at import time; no network calls are made in unit tests.
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used")

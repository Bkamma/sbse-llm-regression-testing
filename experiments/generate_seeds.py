"""Generate a cached LLM initialization for each adjacent release pair."""
import os
from pathlib import Path
from dotenv import load_dotenv
from vp8sbse.data import available_pairs, load_instance
from vp8sbse.llm import generate_seeds

load_dotenv()
model = os.environ.get('OPENAI_MODEL')
if not os.environ.get('OPENAI_API_KEY') or not model:
    raise SystemExit('Set OPENAI_API_KEY and OPENAI_MODEL in .env first.')
for old, new in available_pairs('data/VP8'):
    path = Path('seeds') / f'{old}__{new}.json'
    if path.exists():
        print(f'Reusing {path}', flush=True)
        continue
    print(f'Generating {old} to {new}', flush=True)
    generate_seeds(load_instance('data/VP8', old, new), path, model)

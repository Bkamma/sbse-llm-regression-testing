"""Reproduce the recorded budget study into a fresh output root."""
import argparse
from pathlib import Path

from vp8sbse.analysis import analyze
from vp8sbse.experiments import run_batch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output-root', default='results/budget_reproduction',
                        help='New directory for raw runs and analysis')
    args = parser.parse_args()
    output_root = Path(args.output_root)
    if output_root.exists():
        raise FileExistsError(f'Output root exists: {output_root}. Choose a fresh directory.')
    output_root.mkdir(parents=True)
    for budget in (120, 600, 3000):
        config = Path('experiments') / f'budget_{budget}.json'
        out = output_root / f'budget_{budget}'
        print(f'Running budget {budget}', flush=True)
        run_batch(config, out, progress=print)
        print(f'Analyzing budget {budget}', flush=True)
        analyze(out, output_root / f'budget_{budget}_analysis')


if __name__ == '__main__':
    main()

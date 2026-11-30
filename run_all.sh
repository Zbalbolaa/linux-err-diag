#!/usr/bin/env bash
# Linux Error Diagnoser — one command for setup, tests and the Lab 9 evaluation.
#
#   bash run_all.sh                 # data setup: venv, eval set, tests, Arch Wiki corpus, man pages, coverage
#   bash run_all.sh --no-fetch      # same, but reuse data/corpus.jsonl and data/man (no download)
#   bash run_all.sh --eval          # + install the ML stack and execute both notebooks headless
#   bash run_all.sh --no-fetch --eval
#
# --eval writes notebooks/*.executed.ipynb and results/ (summaries, figures).
# Gemini parts run only if GEMINI_API_KEY is set:  export GEMINI_API_KEY=...   (never commit it)
# Authors: Yasser BENDI · Yassir ALAKHOUCH — UIR
set -euo pipefail
cd "$(dirname "$0")"

FETCH=1; EVAL=0
for arg in "$@"; do
  case "$arg" in
    --no-fetch) FETCH=0 ;;
    --eval)     EVAL=1 ;;
    -h|--help)  sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option: $arg (see --help)"; exit 1 ;;
  esac
done
NOTEBOOKS=(notebooks/02_lab9_final.ipynb notebooks/03_finetune_synthetic.ipynb)
TOTAL=$(( EVAL ? 8 : 6 ))
step() { printf '\n\033[1;34m==> [%s/%s] %s\033[0m\n' "$1" "$TOTAL" "$2"; }

step 1 "Python environment (.venv)"
[[ -d .venv ]] || python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q --disable-pip-version-check requests beautifulsoup4 pytest
echo "ok ($(python --version))"

step 2 "Eval set (24 hand-written cases) + synthetic set (1,134 errors, 112 templates)"
python scripts/build_eval_set.py
python scripts/gen_synthetic.py

step 3 "Tests (risk flagger)"
python -m pytest -q tests

if [[ $FETCH -eq 1 ]]; then
  step 4 "Arch Wiki corpus (~10 min)"
  python scripts/fetch_archwiki.py --out data/corpus.jsonl.tmp
  mv data/corpus.jsonl.tmp data/corpus.jsonl
else
  step 4 "Arch Wiki corpus: skipped (--no-fetch)"
  [[ -f data/corpus.jsonl ]] || { echo "data/corpus.jsonl missing, rerun without --no-fetch"; exit 1; }
fi

if [[ $FETCH -eq 1 ]] && command -v man >/dev/null 2>&1; then
  step 5 "Man pages"
  bash scripts/fetch_manpages.sh data/man | grep -c '^ok' | xargs -I{} echo "{} man pages saved in data/man/"
else
  step 5 "Man pages: skipped ($( [[ $FETCH -eq 0 ]] && echo '--no-fetch' || echo 'man not installed' )) — $(ls data/man 2>/dev/null | wc -l) already in data/man/"
fi

step 6 "Coverage check"
python scripts/check_coverage.py

if [[ $EVAL -eq 1 ]]; then
  step 7 "ML stack (CPU torch, sentence-transformers, BM25, scikit-learn, Gemini SDK)"
  for NB in "${NOTEBOOKS[@]}"; do [[ -f "$NB" ]] || { echo "$NB not found"; exit 1; }; done
  python -c "import torch" 2>/dev/null || \
    pip install -q --disable-pip-version-check torch --index-url https://download.pytorch.org/whl/cpu
  pip install -q --disable-pip-version-check rank_bm25 sentence-transformers scikit-learn scipy \
      pandas matplotlib google-genai transformers nbclient nbformat ipykernel
  echo "ok"

  step 8 "Notebooks, headless: Lab 9 pipeline (~10 min + Gemini) and fine-tuning on synthetic data (~8 min CPU)"
  if [[ -z "${GEMINI_API_KEY:-}" ]]; then
    echo "GEMINI_API_KEY not set: retrieval, classifier, flagger and analysis run; Gemini sections are skipped."
  fi
  python - "${NOTEBOOKS[@]}" <<'PY'
import sys, time, nbformat
from nbclient import NotebookClient
for src in sys.argv[1:]:
    nb = nbformat.read(src, as_version=4)
    t0 = time.time()
    # run from the repo root so data/, src/ and results/ resolve exactly as in Colab
    NotebookClient(nb, timeout=None, kernel_name="python3", resources={"metadata": {"path": "."}}).execute()
    out = src.replace(".ipynb", ".executed.ipynb")
    nbformat.write(nb, out)
    print(f"{src}: executed in {time.time() - t0:.0f} s -> {out}")
PY
  echo "results -> results/ (summary.json, figures)"
fi

printf '\n\033[1;32mAll done.\033[0m\n'

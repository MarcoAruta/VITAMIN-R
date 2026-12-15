# Installation and usage

Start with the platform-specific commands in the [main README](../README.md). Run the following commands inside `VITAMIN_R_CF` using the environment created there. On Windows, replace `python` with `.\.venv\Scripts\python.exe` if the environment is not activated.

## Command-line model checking

```bash
python -m model_checker.natatl_cli --model examples/natatl_cf/history_alias.txt --formula "<{1,2},3>F goal" --semantics recall --mode full --atl-prefilter --timeout 60
python -m model_checker.natatl_cli --model examples/natatl_cf/history_alias.txt --formula "<{1,2},3>F goal" --semantics memoryless --mode full --atl-prefilter --timeout 60
```

Use `--help` for the supported options. Add `--collect-evidence --json result.json` to save a machine-readable result. Modes: `baseline`, `cache`, `cex`, `combined`, `full`. Compare baseline and full using the same model, formula, semantics and prefilter setting. A high bound does not imply a high minimum strategy cost.

## Optional local LLM

The default interface needs no language model. To enable the optional paraphrase feature, install and start Ollama and download a chat model supporting JSON output (example: `ollama pull qwen2.5:7b`). The model must fit your available RAM; the core verifier does not require it.

macOS / Linux:

```bash
export VITAMIN_EXPLAIN_LLM_MODEL=qwen2.5:7b
export VITAMIN_EXPLAIN_LLM_URL=http://127.0.0.1:11434/api/chat
python demo/natatl_counterfactual_demo.py
```

Windows (PowerShell):

```powershell
$env:VITAMIN_EXPLAIN_LLM_MODEL = "qwen2.5:7b"
$env:VITAMIN_EXPLAIN_LLM_URL = "http://127.0.0.1:11434/api/chat"
.\.venv\Scripts\python.exe demo\natatl_counterfactual_demo.py
```

In **Explain Verdict**, select a completed execution and use **Ask local LLM**. The model receives structured evidence facts; it does not decide the truth of the formula. Evidence IDs are checked, but semantic correctness of the paraphrase is not established by that check. The deterministic explanation remains available without Ollama. Only loopback endpoints are supported.

## Tests

```bash
python -m pip install -e ".[dev,benchmarks]"
python -m unittest discover -s demo/natatl_lab -p "test_*.py" -v
python -m pytest model_checker/tests/unit/
```

The interface tests include mocked checker responses; they are not a replacement for algorithm regression tests. Historical logs in `validation/` record earlier executions and are not evidence of a fresh test on your machine.

## New internal ablation runs

```bash
python experiments/natatl_cf/run.py --preset smoke --out runs/local_smoke --timeout 30 --memory-mb 4096
python experiments/natatl_cf/run.py --preset pilot --semantics recall --modes baseline,full --atl-prefilter --repeat 1 --out runs/local_recall_pilot --timeout 60 --memory-mb 4096
```

These are fresh diagnostic experiments, not commands that reconstruct the exact historical 360-run campaign. Use distinct output directories. See [the runner protocol](../VITAMIN_R_CF/experiments/natatl_cf/README.md) for manifests, custom cases, resumption and measurement definitions.

The commands follow the included source and package metadata. They are intended for Python 3.11/3.12; a new cross-platform installation test has not been performed for this documentation update.

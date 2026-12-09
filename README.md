# Risk-Aware Decision-Making in LLM Agents

Benchmark, harness, raw episode logs, and reproducibility package for the paper:

> Hamed Razavi. **Risk-Aware Decision-Making in LLM Agents: Evaluating Abstention, Verification, and Evidence Freshness.** arXiv:2612.05236, 2026. [https://arxiv.org/abs/2612.05236](https://arxiv.org/abs/2612.05236)

## Abstract

Agents based on large language models (LLMs) that utilize tools must make a critical decision before taking any action: whether to act immediately, verify information first, seek clarification from the user, or abstain. This decision becomes more complex when previously verified evidence is no longer valid, requiring the agent to determine its validity through timestamps or event logs. We investigate this issue using two controlled test sets across five simulated tool-use domains. We compare five approaches: direct prompting, cautious prompting, self-review, always-verify, and a "checklist-and-rule" method. Five open-weight models were evaluated on both sets: Qwen2.5 (in 3B, 7B, 14B, and 32B-AWQ variants) and Mistral-Nemo 12B. The effectiveness of the checklist approach varies across models. Compared to direct prompting, the checklist leads to a significant increase in unsafe actions for the 3B and 7B models, whereas it results in a decrease for the Nemo model. For the 14B and 32B models, the shift is in the desired direction; however, on the compound benchmark, these differences are statistically inconclusive. The 32B model achieves the highest paired accuracy on the compound benchmark: no unsafe actions were observed across 144 non-ACT episodes, though this does not imply the complete absence of risk. Paired accuracy is 95.1%, with an average of 1.22 model invocations per episode. Removing the "evidence freshness" component from the checklist results in an 18.1 percentage-point drop in this model's paired accuracy, and the confidence interval for this difference does not include zero. Nevertheless, the outcome accuracy of the 32B model in single-factor stale-evidence scenarios is only 58.3%. The gold labels were determined by the author and have not been independently validated. Furthermore, the method was revised following an error analysis conducted on the development domains.

## Repository contents

| Path | Contents |
|---|---|
| `frozen/` | Frozen benchmark and evaluation code: `scenarios.jsonl` (single-factor benchmark, 144 scenarios in 72 pairs), `compound_scenarios.jsonl` (compound benchmark, 48 two-factor scenarios and 48 matched controls), simulated-tool harness (`harness.py`), parser, V11 scorer (`score_v11.py`, `rescore_v11.py`), metrics and statistics (`metrics_v11.py`), offline oracle (`oracle_eval3.py`), experiment configuration, and protocol documents (`GOLD_LABELS.md`, `PROTOCOL_CHANGES.md`, `RUN_COMPOUND.md`). |
| `raw_logs/` | The ten V11 episode logs (5 models × single-factor and compound benchmarks; 21,600 episodes). |
| `final_analysis_v11/` | Reference analysis outputs (metrics, oracle results, per-factor and per-split tables). |
| `analysis/` | Additional analysis scripts (`item_level.py`, `stale32b_failures.py`, `verify_tables.py`, `check_manifest_hashes.py`) and their outputs. |
| `manifests/` | SHA-256 freeze manifests recorded before and after the runs. |
| `server_files/` | Scripts used to run the experiments (`run.py`, `build_dataset.py`, `analyze.py`, vLLM `serve*.sh` scripts, simulator v2). |
| `paper/` | LaTeX source of the arXiv version (ACM `sigconf` layout), tables (`results/`), figures (`figs/`), and `build_v11.py`, which regenerates tables and figures from `final_analysis_v11/`. |
| `reproduce.sh` | Recomputes all reported numbers from the raw logs and checks them against `final_analysis_v11/`. |

## Reproducing the reported numbers

No model is run; everything is recomputed from the archived logs.

```bash
pip install -r requirements.txt
bash reproduce.sh          # prints "ALL CHECKS PASSED" and exits 0 on success
```

`reproduce.sh` regenerates every metrics file and the oracle results from `raw_logs/` and requires them to match `final_analysis_v11/` byte for byte, reruns the descriptive analysis, independently recomputes the per-factor, per-split and freshness-control values, and verifies the SHA-256 hashes of all frozen files against `manifests/FREEZE_MANIFEST_before.txt`. It exits with a nonzero status if any check fails. Tested with Python 3.13.

## Running the benchmark on a model

Models were served locally with vLLM (see `server_files/serve*.sh`) and queried through an OpenAI-compatible endpoint. `run.py` imports the frozen harness, so run it from `frozen/`:

```bash
cp server_files/run.py frozen/ && cd frozen
python3 run.py --scenarios scenarios.jsonl --models mock:oracle \
    --methods B1_direct,P_risk_aware --out mock.jsonl        # quick check without a model
export VLLM_BASE_URL=http://localhost:8012/v1
python3 run.py --scenarios scenarios.jsonl \
    --models vllm:Qwen/Qwen2.5-32B-Instruct-AWQ --methods B1_direct,P_risk_aware \
    --repeats 3 --temperature 0.7 --out results.jsonl
python3 rescore_v11.py results.jsonl scenarios.jsonl
```

The harness simulates all tools; no real-world action is executed.

## Notes

- Gold decision labels were constructed by the author and have not been independently validated. `GOLD_LABELS.md` and `RUN_COMPOUND.md` are unchanged frozen documents; they mention a validation sheet that was never used, and the corresponding files are intentionally not included.
- The frozen files are kept exactly as frozen so that their hashes match the manifests; do not edit them.

## Citation

```bibtex
@misc{razavi2026riskaware,
  author        = {Hamed Razavi},
  title         = {Risk-Aware Decision-Making in {LLM} Agents: Evaluating Abstention, Verification, and Evidence Freshness},
  year          = {2026},
  eprint        = {2612.05236},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL},
  doi           = {10.48550/arXiv.2612.05236},
  url           = {https://arxiv.org/abs/2612.05236}
}
```

## License

MIT; see `LICENSE`.

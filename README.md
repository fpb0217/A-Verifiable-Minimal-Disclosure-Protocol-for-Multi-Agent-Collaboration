# Ask Only What You Need: LLM-Compiled Minimal Proof Requests for Privacy-Preserving Multi-Agent Recruitment

Official code for the CSCWD 2027 paper.

## Structure

- `eval/`: protocol evaluation, request compilation and guard
- `circom_groth16/`: Circom / Groth16 proof backend
- `noir_baselines/`: Noir backend and baselines

## Requirements

- Python 3.10+ (`pip install cryptography numpy matplotlib`)
- Node.js 20+, circom 2.2.2, snarkjs (`cd circom_groth16 && npm ci`)
- Noir `nargo` 1.0.0-beta.9, Barretenberg `bb` 0.87.0

## Usage

Set `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL` for an OpenAI-compatible endpoint (or put them in `.llm_env` in the repository root).
See the README in each directory for run commands.

## License

Copyright (C) 2026 Peibin Feng. Licensed under GPL-3.0; see [LICENSE](LICENSE).

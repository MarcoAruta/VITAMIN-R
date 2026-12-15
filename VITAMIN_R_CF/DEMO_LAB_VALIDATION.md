# VITAMIN-R Strategy Lab validation (2026-11-16)

- Four unittest tests: CGS example graph decoding, dimension error, size limit, local-only UI assets: **passed**.
- JS syntax `node --check demo/natatl_lab/app.js`: **passed**.
- Local browser UI evaluated by Playwright with exact current HTML/CSS/JS and mocked endpoint transport (real stored response payloads): **zero JS errors**; scenario cards, 4 graph nodes, evidence selector, paired metrics, witness panel rendered.
- Local HTTP requests to `GET /api/examples`, `POST /api/graph`, `GET /api/health`: **passed**.
- Real backend localhost `POST /api/check`, history_alias, same formula, Recall baseline/full: **both VERIFIED_TRUE**, witness complexity 3; full returned 2 failure evidence certificates. Timings were environment-specific smoke values, not benchmark measurements.
- Real backend CLI `history_alias` in memoryless, selected root state: **VERIFIED_FALSE**.
- The build environment lacked standalone `ply` and had NumPy 2.3.5; this validation temporarily used a compatible vendored PLY from the environment and installed the local package with `--no-deps`. On Windows/Python 3.12, the documented `pip install -e .` resolves the pinned dependencies normally. **Do not claim a full conformance or correctness test from these smoke checks.**
- Public Workbench website and its private deployment were not modified or accessed for editing.

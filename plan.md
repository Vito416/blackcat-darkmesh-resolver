1. **Refactor `handlers.ApplyPolicyBundle` in `ao/resolver/process.lua`**
    - The `handlers.ApplyPolicyBundle` function currently exceeds 200 lines and is overly complex, handling normalization and state updating for numerous sections of the resolver state (policy mode, fail open, cache hints, execution flow, auto DNS, and various policies: hosts, sites, routes, DNS proof state).
    - I will split this logic into a few well-named internal helper functions that parse/normalize fields and update state, keeping the main handler concise and readable:
        - `apply_bundle_mode_and_settings`: Extracts/validates policyMode, failOpen, cacheHints, executionFlow, and autoDns. Updates state if successful.
        - `apply_bundle_policies`: Normalizes host/site/route/dns policies, checks centralized writes, validates the graph, and updates state.
        - `apply_bundle_meta`: Updates bundle metadata.
        - `build_bundle_response`: Constructs the ok response object.
    - These specific refactor parts could be adjusted.

2. **Run Drift Checks and Re-Generate Addon**
    - Since `ao/resolver/process.lua` is the canonical source and there is a script `scripts/generate-hb-addon-from-canonical.py`, I will run the drift check / generator script to ensure `ops/live-vps/runtime/hb/addons/darkmesh-resolver@1.0.lua` is updated.
    - I'll run `npm run check:hb-addon-drift` to confirm if it detected differences, and then `npm run build:hb-addon` to regenerate.

3. **Re-build `dist/resolver-bundle.lua`**
    - The instructions state `npm run build:resolver-bundle` should be run when Lua code is updated.
    - I'll run it and check if it updates correctly.

4. **Run Tests**
    - Run the testing suite to make sure nothing was broken by the refactor:
        - `npm run test:fixtures`
        - `npm run test:ao`
        - `npm run test:ao:centralized-bundle-writes`

5. **Pre-commit Steps**
    - Complete pre commit steps to ensure proper testing, verification, review, and reflection are done.

6. **Submit**
    - Submit the pull request with a descriptive branch name and description.

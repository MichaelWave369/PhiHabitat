# ΦHabitat Living Horizon Observatory

This optional, local UI is a React + TypeScript + Vite client for the Python simulator's same-origin loopback server. Build in this directory with Node 22.12+ using `npm ci`, `npm test`, and `npm run build`. Open the loopback URL printed by the Python launcher, not by opening the HTML directly. No model downloads, GPU, outside service, account, analytics, production actuator, or deployment is needed. The browser only accesses local `/api/models`, `/api/history`, and `/api/run`.

1. Pick a synthetic profile or customize its seed, ticks, fault and severity.
2. Run the scenario and explore nine tabs (Left/Right arrows, Home and End work). Read exact chart sample values, station metrics, modeled dependencies, assumptions, accounting, and Guardian evidence.
3. Pin a result, then run another case to compare equivalent station series on a shared vertical scale. Horizontal space spans each result's own tick length; use equal tick lengths for direct per-tick comparisons or inspect exact values.
4. Export the response body exactly as received. Local import previews the configuration without running anything. Run explicitly to check for a byte-for-byte match against the imported file. Browser comparison is not authentication, a statistical test, or a replacement for independent Python replay.

History reflects receipts from this Python backend only; selecting an imported file does not append to history. Synthetic policy decisions do not authorize real action or prove safe field operations.

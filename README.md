# ΦHabitat · Operation Living Horizon

PHI369 Labs · Repository 368 · MIT

A local research environment for **synthetic** habitat stocks, service demand, failure and recovery. Profiles are scenario labels, not physical operating conditions or validated habitat designs. Nothing here is approved to support an inhabitant or control equipment.

Essential services are allocated without financial, social or productivity inputs. No result can grant operational authority. Start with the [constitution](docs/constitution.md) and [acceptance gates](docs/gates.md). Run `python -m unittest discover -s tests -v` with Python 3.12.

## Run on Windows

With Python 3.12 and Node.js 22.12+ in a clone, run:

```powershell
npm --prefix studio ci --ignore-scripts --no-audit --no-fund
npm --prefix studio run build
npm --prefix studio test
py -3 -m unittest discover -s tests -v
py -3 -m phihabitat.acceptance
py -3 -m phihabitat.observatory
```

Open http://127.0.0.1:8768/ and select a synthetic scenario. Stop the server with Ctrl+C. The browser uses only local data after setup. Node obtains the pinned public build dependencies during installation. The journal defaults to .phihabitat/research.sqlite inside the operator's home directory. To use another local file pass --journal. To replay an exported result without mutating the journal, use `py -3 -m phihabitat.replay .\export.json`. On Linux substitute python3 for py -3.

See [coupling and limits](docs/integration.md), [formal scope](docs/r09.md) and [measured acceptance](docs/acceptance.md). This is not a deployed service or validated habitat.

[Rung receipts and audited commit identities](docs/rung-receipts.md).

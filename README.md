# farms-logistics

[![CI](https://github.com/Pablo-Dominguez/farms-logistics/actions/workflows/ci.yml/badge.svg)](https://github.com/Pablo-Dominguez/farms-logistics/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Strategic design of a farm-to-biomethane supply chain. A mixed-integer program
decides where to open **drying plants** and **biomethane plants**, and how to
route **slurry**, **dried product**, **methane** and **fertiliser** through the
network, minimising the sum of the fixed opening costs and the transport costs.

```
farms --slurry--> drying plants --dried product--> biomethane plants --methane--> pipeline injection points
                                                        |
                                                        +--fertiliser--> farms
```

The code is a cleaned and solver-agnostic re-release of the experimental code of
the PhD thesis of Pablo Domínguez Balbás. Gurobi has been replaced by
open-source solvers (**HiGHS** by default, CBC as an alternative), pickled
artefacts have been replaced by versioned JSON, and the notebooks no longer
embed several megabytes of `plotly.js`.

What you get out of the box:

- a **documented MILP** (`build_model`) with a compact `Solution` API for the
  opening decisions, the four flow layers and a cost breakdown;
- **reproducible instances** — the generator is bit-for-bit compatible with the
  original experiments (default seed `1998`) — plus province instances built
  from the Spanish livestock census;
- **open-source solvers**, HiGHS by default and CBC as a fallback, with time
  limits, MIP gaps and clean status reporting;
- a **benchmark CLI** that reproduces the fixed-cost sweeps of the thesis and
  writes the same wide tables;
- **three executed notebooks**, a 63-test **pytest** suite and CI on four Python
  versions.

The repository is meant as a **showcase**: the model and the tooling around it,
packaged so that they can be read, reused and cited. It is not
collaboration-heavy, but issues and pull requests are welcome.

## Contents

- [Installation](#installation)
- [Quick start](#quick-start)
- [The model](#the-model)
- [Instances](#instances)
- [Solvers](#solvers)
- [Reproducing the experiments](#reproducing-the-experiments)
- [Project layout](#project-layout)
- [Development](#development)
- [Citation and license](#citation-and-license)

## Installation

```bash
git clone https://github.com/Pablo-Dominguez/farms-logistics.git
cd farms-logistics
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

`pip install -e .` alone installs the runtime dependencies (`numpy`, `pandas`,
`plotly`, `pulp`, `highspy`, `openpyxl`); the `dev` extra adds `pytest` and the
notebook runner. `requirements.txt` lists the same packages for environments
that are built without a PEP 517 build step.

PuLP is pinned to `>=3.0,<4`: the 4.x series is a breaking rewrite of the
variable and constraint API.

## Quick start

```python
import farms_logistics as fl

instance = fl.Instance(10, prod_min=1_000, prod_max=10_000)   # 10 farms
model = fl.build_model(instance)                              # PuLP MILP
solution = fl.solve(model, solver="highs", time_limit=60)

print(solution.status, solution.objective)
print(solution.cost_breakdown())
solution.flows().head()
```

`instance.describe()`, `model.num_variables` and `model.num_constraints` give a
quick overview, and `fl.plot_instance(instance, solution)` draws the network and
the flows with plotly. Instances and solutions are written as plain JSON:

```python
instance.save("instances/demo.json")
fl.save_solution(solution, "out/demo_solution.json")
restored = fl.load_solution("out/demo_solution.json")
```

The same walk-through is available as a notebook
([`notebooks/01_quickstart.ipynb`](notebooks/01_quickstart.ipynb)).

## The model

Sets: farms `N`, drying plant candidates `M`, biomethane plant candidates `L`,
pipeline injection points `R`.

| symbol | meaning |
| --- | --- |
| `p_i` | slurry produced by farm `i` (t/year), `P = sum_i p_i` |
| `delta` | fraction of slurry converted into dried product |
| `gamma1`, `gamma2` | fractions of dried product converted into methane and fertiliser |
| `f1`, `f2` | fixed opening costs of a drying plant and of a biomethane plant |
| `c^gp1_ij`, `c^p1p2_jk`, `c^p2r_ks`, `c^p2g_ki` | unit transport costs of the four layers |
| `y1_j`, `y2_k` | binary opening decisions |
| `x1_ij`, `x2_jk`, `z1_ks`, `z2_ki` | slurry, dried product, methane and fertiliser flows |

Objective: minimise `f1 * sum_j y1_j + f2 * sum_k y2_k` plus the four transport
terms `sum c^gp1 x1 + sum c^p1p2 x2 + sum c^p2r z1 + sum c^p2g z2`.

Constraints:

| name | expression | index |
| --- | --- | --- |
| farm flow | `sum_j x1_ij = p_i` | `i in N` |
| drying capacity | `sum_i x1_ij <= P y1_j` | `j in M` |
| drying flow | `sum_k x2_jk = delta * sum_i x1_ij` | `j in M` |
| biomethane capacity | `sum_j x2_jk <= delta * P y2_k` | `k in L` |
| methane flow | `sum_s z1_ks = gamma1 * sum_j x2_jk` | `k in L` |
| fertiliser flow | `sum_i z2_ki = gamma2 * sum_j x2_jk` | `k in L` |
| split plants | `y1_j + y2_j <= 1` | `j in M` (optional) |

The last row forbids opening a drying plant and a biomethane plant on the same
site; it is controlled by `build_model(instance, split_plants=False)`. With `n`
farms the model has `2n + 4n^2` variables and `7n` constraints (`6n` without the
split rule); the full formulation is documented in
[`src/farms_logistics/model.py`](src/farms_logistics/model.py).

## Instances

### Random instances

`Instance` samples `n` farms uniformly on a `side x side` square (100 x 100 km
by default) and draws the slurry production of each farm uniformly between
`prod_min` and `prod_max`. Every farm is also a candidate drying plant, a
candidate biomethane plant and a pipeline injection point, so `m = l = r = n`
and the four layers share their coordinates; `Instance.from_components(...)`
accepts separate locations for each layer when a study needs them.

```python
instance = fl.Instance(
    n=20,
    prod_min=1_000,            # t slurry per farm and year
    prod_max=10_000,
    drying_cost_order=1,       # f1 = floor(sqrt(total)) / 10**1
    methane_cost_order=-1,     # f2 = floor(sqrt(total)) / 10**-1
    side=100.0,                # km
    seed=fl.DEFAULT_SEED,      # 1998, the seed of the thesis runs
)
```

The conversion factors `delta`, `gamma1` and `gamma2` are drawn uniformly from
`(0, 1)`. The random stream is consumed in a fixed order (locations,
production, `delta`, `gamma1`, `gamma2`), so the same arguments always give the
same instance, and the default seed reproduces the instances of the original
research runs bit for bit.

### Province instances from the livestock census

`data/ine_ds.xlsx` is the Spanish livestock census workbook (INE) used in the
thesis: number of farms and heads of cattle, sheep, goats and pigs per size
stratum, for the provinces of Andalucía and Cataluña.
`src/farms_logistics/data/ine_results.csv` is the aggregated table that ships
with the package:

| column | meaning |
| --- | --- |
| `n_min`, `n_agg` | smallest / total number of farms across the four animal categories |
| `ugt_total` | livestock units |
| `head_yield` | slurry production, `sum(heads * manure yield)` in t/year |
| `yield_mean`, `yield_std` | mean and standard deviation of the slurry production of the size strata |
| `area` | province area in km² |

`python scripts/build_ine_dataset.py` rebuilds the table from the workbook and
verifies that it matches the packaged copy (`--write` overwrites it). Manure
yields are 7.3 t/head/year for cattle, 0.5 for sheep, 0.5 for goats and 1.6 for
pigs (`farms_logistics.MANURE_T_PER_HEAD_YEAR`); the province areas are in
`farms_logistics.PROVINCE_AREAS_KM2`.

```python
from farms_logistics import available_provinces, province_instance

available_provinces()                       # 14 rows: 2 aggregates + 12 provinces
instance = province_instance("43 Tarragona", n=20, distribution="normal")
print(instance.total_prod, instance.side)   # t/year and km
```

The province total is spread over the `n` sampled farms with `uniform`
(default), `exponential` or `normal` weights; the normal weights use the mean
and standard deviation of the census strata and are floored to keep farm sizes
positive. Default `n` is the number of farms in the census, which is far too
large for the MILP, so studies choose a representative `n`.
[`notebooks/02_province_instances.ipynb`](notebooks/02_province_instances.ipynb)
shows the whole flow.

## Solvers

| `solver` | backend | notes |
| --- | --- | --- |
| `"highs"` (default) | `highspy` | fast MIP solver, reports its own status, MIP gap and dual bound |
| `"cbc"` | CBC bundled with PuLP | fallback; PuLP only exposes an integer-feasible flag, so an interrupted run is reported as `"Feasible"` |

```python
solution = fl.solve(model, solver="highs", time_limit=120, gap=1e-4, threads=4)
solution.status      # "Optimal", "Time limit reached", "Feasible", "Infeasible", ...
solution.mip_gap     # reported by HiGHS, None when the solver gives no gap
solution.best_bound  # dual bound at termination, when available
```

`Solution.status` is `"Optimal"` only when optimality was proved. When a time
limit or a MIP gap stops the search with an incumbent, the best solution found
is returned together with its status; when no solution is found the flow
matrices are zero and `objective` is `None`. The test suite checks that HiGHS
and CBC reach the same optimum on the same instance.

## Reproducing the experiments

The computational study varies the two fixed-cost orders
`f1 = floor(sqrt(P)) / 10**k1` and `f2 = floor(sqrt(P)) / 10**k2` over
`k1, k2 = -4 ... 4` (81 combinations), for instance sizes 50, 75 and 100 and
four slurry production ranges per farm, recording the runtime, the MIP gap and
the number of open plants.

```bash
farms-logistics-benchmark --n 50 --prod-min 100 --prod-max 1000
farms-logistics-benchmark --n 100 --prod-min 10000 --prod-max 100000 \
    --solver cbc --time-limit 600 --output out/attributes/cbc_size100
```

The command writes the raw sweep (`sweep_<low>_<high>.csv`) and the wide tables
used in the write-up (`Runtime_*.csv`, `MIPGap_*.csv`, `nopenp1_*.csv`,
`nopenp2_*.csv`) to `out/attributes/instance_size<N>` unless `--output` is
given. The same functions are available from Python:

```python
from farms_logistics.benchmark import attribute_sweep, save_grids, to_grid

sweep = attribute_sweep(50, production_range=(100, 1_000), cost_orders=range(-4, 5))
to_grid(sweep, "open_drying")
save_grids(sweep, "out/attributes/instance_size50")
```

[`notebooks/03_fixed_cost_sweep.ipynb`](notebooks/03_fixed_cost_sweep.ipynb)
walks through a small sweep.

`results/attributes/` keeps the tables and heat maps of the original **Gurobi**
runs for reference. They are not regression targets: runtimes and gaps depend
on the solver, its version and the hardware, and the open-source solvers will
not reproduce those numbers. What *is* reproducible is the instance generation —
the generator consumes the random stream in the same order as the original code,
so the same seed gives the same instances — and the optimal solutions of the
smaller instances, which HiGHS and CBC agree on.

| Runtime (s), 50 farms, 100–1000 t | Open drying plants, 50 farms, 1000–10000 t |
| --- | --- |
| ![Runtime heat map](results/attributes/vm_instance_size50/Runtime_100_1000.png) | ![Open drying plants heat map](results/attributes/vm_instance_size50/nopenp1_1000_10000.png) |

Rows are the drying-plant cost order `k1`, columns the biomethane-plant cost
order `k2`. The tables are 9 x 9 grids; `results/attributes/*/` contains the
full set for 50, 75 and 100 farms.

## Project layout

```
farms-logistics/
├── src/farms_logistics/
│   ├── instance.py      random instance generation, cost matrices
│   ├── ine.py           census data, province-based instances
│   ├── model.py         PuLP formulation, solver interface
│   ├── solution.py      opening decisions, flows, cost breakdown
│   ├── io.py            versioned JSON serialisation, LP export
│   ├── plotting.py      plotly network figures
│   ├── benchmark.py     fixed-cost sweeps and wide tables
│   ├── cli.py           farms-logistics-benchmark entry point
│   └── data/            packaged census dataset
├── data/ine_ds.xlsx     raw livestock census workbook
├── notebooks/           executed examples (outputs stripped)
├── scripts/             dataset rebuild and audit
├── results/attributes/  archived Gurobi tables and heat maps
├── tests/               pytest suite
└── .github/workflows/   CI: pytest on 3.10-3.13 + notebook execution
```

## Development

```bash
make test        # pytest
make data        # audit the packaged census dataset against the workbook
make sweep       # reproduce one fixed-cost sweep
```

The suite covers the fingerprint of the instance generator, the size and
feasibility of the MILP, agreement between HiGHS and CBC, the JSON round-trips,
the census dataset, the plotly figures and the sweep helpers. CI runs it on
Python 3.10 to 3.13 and executes every notebook.

Bug reports and pull requests are welcome. Please keep the public API
(`farms_logistics.__all__`) backwards compatible and add a test for any new
behaviour.

## Notes on this re-release

- The commercial Gurobi solver has been replaced by PuLP with HiGHS and CBC.
- Instances and solutions are JSON (`schema_version`) instead of pickle, so
  artefacts can be shared safely and read years later.
- The notebooks are re-authored from the original experiment scripts: outputs
  are stripped, and plotly.js is loaded from a CDN instead of being embedded
  (the original notebook was 15 MB).
- Local artefacts (`out/`, `instances/*.json`, `models/*.lp`,
  `figures/*.html`) are ignored by git.
- The commit history of the original private repository is published in the
  `thesis` branch (Gurobi env files, pickled instances and notebook checkpoints
  stripped with `git filter-repo`) and merged into `main`. `main` itself keeps
  the packaged layout, so check out `thesis` to browse the research code as it
  was written.

## Citation and license

If you use this code, please cite the repository and the accompanying PhD
thesis; the metadata is in [`CITATION.cff`](CITATION.cff). The code is released
under the [MIT license](LICENSE).


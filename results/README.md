# Archived results (Gurobi era)

These tables are the artefacts of the computational study of the thesis. They
were produced with **Gurobi**, the commercial solver used before this
repository was prepared for publication; the open-source code in
`src/farms_logistics` reproduces the experiments but not the exact timings.

Each directory holds one *attribute study*: the two fixed-cost orders
`k1, k2 = -4 ... 4` are swept for a given number of farms (`instance_size50`,
`75`, `100`) and a given slurry production range per farm
(`100_1000`, `1000_10000`, `10000_100000`, `100000_500000` tonnes).

| file | content |
| --- | --- |
| `Runtime_<low>_<high>.csv` | wall-clock seconds, rows = drying cost order, columns = biomethane cost order |
| `MIPGap_<low>_<high>.csv` | relative MIP gap reported by Gurobi |
| `nopenp1_<low>_<high>.csv` | number of open drying plants |
| `nopenp2_<low>_<high>.csv` | number of open biomethane plants |
| `*.png` | heat map of the corresponding table, as printed in the write-up |

`instance_size50/` holds the runs on the local machine (only the
`100 - 1000` production range was completed) while `vm_instance_size*/` holds
the full grids run on the virtual machine.

The tables are kept for reference only: they are **not** regression targets,
because runtimes and gaps depend on the solver, its version and the hardware.
To regenerate the same grids with an open-source solver run

```bash
farms-logistics-benchmark --n 50 --prod-min 100 --prod-max 1000
```

which writes `out/attributes/instance_size50/Runtime_100_1000.csv` and friends.

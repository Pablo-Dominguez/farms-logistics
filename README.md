# Farms Logistics

## Description

Farms Logistics is a project that aims to optimize the logistics of farms, drying plants, metane production plants, and injection points within a specified region. The project involves finding the most efficient allocation of resources and transportation routes to minimize costs and maximize productivity.

## Branches

The project repository contains the following branches:

### 1. Main

The `main` branch is the production-ready branch. It represents the stable and tested version of the Farms Logistics project. Commits to this branch should only be made after thoroughly testing and reviewing changes from the `dev` branch.

### 2. Dev

The `dev` branch serves as the development branch for the Farms Logistics project. All ongoing work and feature development should be based on this branch. It may contain experimental features or code that is not yet ready for production. Once features are fully developed and tested, they can be merged into the `main` branch. In this case, it serves the purpose of backing up data.

### 3. Time-Testing

The `time-testing` branch is dedicated to performance and time testing of critical algorithms or processes in the Farms Logistics project. This branch allows for experimenting with optimizations and benchmarking different approaches to ensure optimal performance.

Some findings related to `testing/effort_test` indicate that even though some models had the same parameters and complexity, depending on the initial values of the hyperparameters of the model the times differ unexpectedly.

### 4. Instance_Class_Refactoring

The `instance_class_refactoring` branch is intended for refactoring and restructuring the codebase related to the `instance_class.py` module. Refactoring aims to include GIS and statistical (INE) data over the instances. This branch can be merged back into `dev` once the refactoring is complete.

### 5. Capacities_model

The `capacities_model` branch is focused on implementing a new modeling approach for handling capacities in the Farms Logistics project. This branch explores alternative methods to efficiently manage capacity constraints for farms, drying plants, and metane production plants.

## Files and Functionalities

### 1. instance_class.py

This file contains the constructor of the `Instance` class, which is the core of the Farms Logistics project. The `Instance` class encapsulates various properties and methods related to farms, drying plants (p1), metane production plants (p2), and injection points to the pipeline metane network.

#### Properties

- `Instance.n`: Number of farms in the instance.
- `Instance.m`: Total number of drying plants (p1). Note that every farm is potentially a location for a drying plant, so `n ≤ m`.
- `Instance.l`: Number of metane production plants (p2).
- `Instance.r`: Number of injection points to the pipeline metane network. Similarly, every injection point is considered a potential location for a p2 plant, so `r ≤ l`.
- `Instance.seed`: Seed used to generate randomness for the instance properties. It can be provided as an optional argument when creating the instance `Instance(10, 12, 7, 5, seed=35)`.
- `Instance.filename`: Filename to store the instance. This property is initially defined as `None` and is set once the instance is passed through the function `save_instance`.
- `Instance.g`: Locations of the farms, points randomly generated in the square [0, 100] x [0, 100].
- `Instance.p1_plain`: Locations of the p1 plants that are not farms.
- `Instance.p1`: Complete locations of the p1 plants candidates.
- `Instance.i`: Locations of the injection points.
- `Instance.p2_plain`: Locations of the p2 plants that are not injection points.
- `Instance.p2`: Complete locations of the p2 plants candidates.
- `Instance.prod`: Slurry production of the farms, randomly generated between 100 and 10000.
- `Instance.prof`: Unit benefit per fertilizer received in each farm (currently set to 0).
- `Instance.f1`: Set-up costs for drying plants, randomly generated between 50000 and 100000.
- `Instance.f2`: Set-up costs for production plants, randomly generated between 50000 and 100000.
- `Instance.costs_gp1`: A numpy array containing the unit transportation costs of slurry from farms to drying plants. The array dimensions are n x m.
- `Instance.costs_p1p2`: A numpy array containing the unit transportation cost of dried product from drying plants to metane production plants. The array dimensions are m x l.
- `Instance.costs_p2r`: A numpy array containing the unit transportation cost of metane from metane production plants to injection points. The array dimensions are l x r.
- `Instance.costs_p2g`: A numpy array containing the unit transportation cost of waste from metane production plants to farms. The array dimensions are l x n.
- `Instance.delta`: Portion of slurry converted into dried product, randomly generated between 0 and 1.
- `Instance.gamma1`: Portion of dried product converted into metane, randomly generated between 0 and 1.
- `Instance.gamma2`: Portion of dried product converted into fertilizer, randomly generated between 0 and 1.
- `Instance.capacity`: Capacity of fertilizer for each farm, currently set as a copy of the `Instance.prod` property.

### 2. modules.py

The `modules.py` file contains various useful functions for the modeling process within the Farms Logistics project. For detailed usage of these functions, please refer to `Guide.ipynb`.

## Getting Started

Every owner of the repository can access, pull, push or delete any of the branches and files in this repository. To get started, follow the basic usage of any gitlab repo.

Additionally, useful information of the branches tree can be found over Gitlab sidebar [Code/Repository graph](https://gitlab.com/Pablo-Dominguez/farms_logistics/-/network/main?ref_type=heads).
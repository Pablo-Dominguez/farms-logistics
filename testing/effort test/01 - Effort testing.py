#!/usr/bin/env python
# coding: utf-8

import sys
# setting path
sys.path.append('../../')

from modules import *
from instance_class import Instance

import gurobipy as gp
from gurobipy import GRB

import pandas as pd

import random
random.seed(314)



max_runtime = 0
n = 25
Ao5_seeds = [random.randrange(42,314) for k in range(5)] # generate 5 seeds for the Ao5
n_vec = []
MIPGap_vec = []
Runtime_vec = []

while max_runtime <= (30*60-2):
    print("===============================================================")
    print(f" n = {n} \n")
    temp_MIPGap_vec = []
    temp_Runtime_vec = []
    for rand_seed in Ao5_seeds:
        print(f" => Seed ({rand_seed})")
        temp_instance = Instance(n,seed=rand_seed)
        temp_instance_model = model_instance(temp_instance)
        temp_instance_model.Params.TimeLimit = 30*60
        temp_instance_model.optimize()
        temp_MIPGap_vec.append(temp_instance_model.MIPGap)
        temp_Runtime_vec.append(temp_instance_model.Runtime)
        max_runtime = temp_instance_model.Runtime if max_runtime < temp_instance_model.Runtime else max_runtime
    n_vec.append(n)
    print(f" => Max runtime of this Ao5 n ({max_runtime})")
    MIPGap_vec.append(round(sum(temp_MIPGap_vec)/5,2))
    Runtime_vec.append(round(sum(temp_Runtime_vec)/5,2))
    n = n + 25
    
test_data = {'n': n_vec,
             'MIPGap': MIPGap_vec,
             'Runtime': Runtime_vec}

# Create DataFrame
test_data_df = pd.DataFrame(test_data)
test_data_df.to_excel(r'./effort_results_vm.xlsx', index=False)


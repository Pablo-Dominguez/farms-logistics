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

import os
import shutil

import seaborn as sns

import random
random.seed(314)




k = 75 #test of size k = n 
ranges = [(100,1000),(1000,10000),(10000,100000),(100000,500000)]
parameters = list(range(-4,5))
attributes = ["MIPGap","Runtime","nopenp1","nopenp2"]
save_path = f'./vm_instance_size{k}'

test_dfs = {}

for (p,q) in ranges:
    print(f"\n=> Starting range ({p},{q}) =========================================================================\n")
    pq_data = {}
    for att in attributes:
        pq_data[att] = {}
    for f1 in parameters:
        print(f"\n\t => Starting parameter f1 ({f1}) =========================================================================\n")
        f1col_vecs = {}
        for att in attributes:
            f1col_vecs[att] = [] 
        for f2 in parameters:
            print(f"\n\t \t => Starting parameter f2 ({f2}) =========================================================================\n")
            temp_instance = Instance(k, a=p,b=q,costs_order_f1=f1,costs_order_f2=f2,seed=314)
            temp_instance_model = model_instance(temp_instance)
#             temp_instance_model.Params.TimeLimit = 1000
            temp_instance_model.optimize()
            model_vars = [(index,var) for (index,var) in enumerate(temp_instance_model.getVars()) if var.X >= 0.1] # optimize filtering
            # Create solutions df
            y1_sols_index = [int(var.VarName.split('[')[-1][:-1]) for (index,var) in model_vars if 'y1' in var.VarName]
            y2_sols_index = [int(var.VarName.split('[')[-1][:-1]) for (index,var) in model_vars if 'y2' in var.VarName]
            
            f1col_vecs["nopenp1"].append(len(y1_sols_index))
            f1col_vecs["nopenp2"].append(len(y2_sols_index))
            f1col_vecs["MIPGap"].append(temp_instance_model.MIPGap)
            f1col_vecs["Runtime"].append(temp_instance_model.Runtime)
        for att in attributes:
            pq_data[att][str(f1)] = f1col_vecs[att]
    pq_dfs = {}
    for att in attributes:
        pq_dfs[att] = pd.DataFrame(pq_data[att])
        pq_dfs[att].index = parameters
        pq_dfs[att].index.name = 'f2'
        
    test_dfs[f"{p}_{q}"] = {
        att: pq_dfs[att] for att in attributes}
    

if os.path.exists(save_path):
    shutil.rmtree(save_path)
os.makedirs(save_path)

for rang, dfs in test_dfs.items():
    for key, df in dfs.items():
        df.to_csv(f'{save_path}/{key}_{rang}.csv',float_format='%.2f')
    


# In[11]:

for p,q in ranges:
    plot_dfs = {}
    for att in attributes:
        print(att)
        plot_dfs[att] = pd.read_csv(f'{save_path}/{att}_{p}_{q}.csv', index_col=0)
        #display(plot_dfs[att])
        hmap_temp = sns.heatmap(plot_dfs[att], annot=True)
        fig = hmap_temp.get_figure()
        fig.savefig(f'{save_path}/{att}_{p}_{q}.png')
        fig.clf()
    


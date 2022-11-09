 
import random
import numpy as np
import pandas as pd
import plotly.express as px
import copy
from modules import *


class Instance:
    """
    This is the class Instance. Add more description...
    """
    def __init__(self, n, m,l,r,seed=1998):
        if n > m:
            raise ValueError("El número m de plantas p1 ha de ser mayor que el de granjas n.")
        elif r > l:
            raise ValueError("El número l de plantas p2 ha de ser mayor que el de puntos de inyección r.")
        else:
            # Inicializamos los valores
            self.n = n # nº granjas
            self.m = m # nº de plantas p1 (las granjas se asumen p1)
            self.r = r # nº de puntos de inyección
            self.l = l # nº de plantas p2 (los puntos de inyección se asumen p2)
            self.seed = seed
            random.seed(self.seed)
            self.filename = None
            # Generamos los puntos en [0,100]x[0,100]
            ## Nota: no estoy comprobando que los puntos de p1 no coincidan con los de g, o que los de
            ## p2 coincidan con los de i.
            self.g = [(random.uniform(0, 100),random.uniform(0, 100)) for k in range(0,self.n)]
            self.p1_plain = [(random.uniform(0, 100),random.uniform(0, 100)) for k in range(0,self.m - self.n)]
            self.p1 = self.g + self.p1_plain
            self.i = [(random.uniform(0, 100),random.uniform(0, 100)) for k in range(0,self.r)]
            self.p2_plain = [(random.uniform(0, 100),random.uniform(0, 100)) for k in range(0,self.l - self.r)]        
            self.p2 = self.i + self.p2_plain
            # Slurry production
            self.prod = [random.randrange(100, 10000+1) for k in range(0,self.n)]
            self.prof = [0 for k in range(0,self.n)]
            # Generamos las matrices de costes
            self.costs_gp1 = np.array([[eu_distance(n1,n2) for n2 in self.p1] for n1 in self.g])
            self.costs_p1p2 = np.array([[eu_distance(n1,n2) for n2 in self.p2] for n1 in self.p1])
            self.costs_p2r = np.array([[eu_distance(n1,n2) for n2 in self.i] for n1 in self.p2])
            self.costs_p2g = np.array([[eu_distance(n1,n2) for n2 in self.g] for n1 in self.p2])

            # Set up costs of p1 and p2
            self.f1 = [random.randrange(50000, 100000+1) for k in range(0,self.m)]
            self.f2 = [random.randrange(500000, 1000000+1) for k in range(0,self.l)]

            # Proportions of transforming products.
            self.delta = random.uniform(0,1)
            self.gamma1 = random.uniform(0,1)
            self.gamma2 = random.uniform(0,1)

            # Capacity
            self.capacity = copy.deepcopy(self.prod)

    def plot_farms(self):
        # Create df for plot
        # initialize data of lists.
        data_farms = {'x': [t[0] for t in self.g],
                      'y': [t[1] for t in self.g],
                      'type': ['farm']*len(self.g)}

        # Create DataFrame
        farms_df = pd.DataFrame(data_farms)
        # initialize data of lists.
        data_p1 = {'x': [t[0] for t in self.p1_plain],
                      'y': [t[1] for t in self.p1_plain],
                      'type': ['p1']*len(self.p1_plain)}

        # Create DataFrame
        p1_df = pd.DataFrame(data_p1)
        # initialize data of lists.
        data_p2 = {'x': [t[0] for t in self.p2_plain],
                      'y': [t[1] for t in self.p2_plain],
                      'type': ['p2']*len(self.p2_plain)}

        # Create DataFrame
        p2_df = pd.DataFrame(data_p2)
        # initialize data of lists.
        data_iny = {'x': [t[0] for t in self.i],
                      'y': [t[1] for t in self.i],
                      'type': ['iny']*len(self.i)}

        # Create DataFrame
        iny_df = pd.DataFrame(data_iny)

        plot_df = pd.concat([farms_df,p1_df,p2_df,iny_df], ignore_index = True)
        farm_plot = px.scatter(plot_df, x="x", y="y", color_discrete_sequence=['#060606','#BF4040','#1980FB', '#FED138'],color='type', symbol="type")
        farm_plot.update_xaxes(range=[-2, 102])
        farm_plot.update_yaxes(range=[-2, 102])
        return(farm_plot)
        
        
        
        
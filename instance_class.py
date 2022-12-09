 
import random
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
import copy
import math
from datetime import datetime
from modules import *


class Instance:
    """
    This is the class Instance. Add more description...
    """
    def __init__(self, n, m,l,r, perc_p1 = 0.10, perc_p2 = 0.10,seed=1998):

        # Inicializamos los parámetros
        self.n = n # nº granjas
        self.perc_p1 = perc_p1
        self.m = m # nº de plantas p1 (además de las granjas candidatas a p1, definidas por perc_p1)
        self.r = r # nº de puntos de inyección
        self.perc_p2 = perc_p2
        self.l = l # nº de plantas p2 (además de las puntos de inyección candidatos a p2, definidos por perc_p2)
        self.seed = seed
        random.seed(self.seed)
        self.filename = f'instance_{n}-{m}-{l}-{r}_{datetime.now().strftime("%Y%m%d-%H%M")}'


        # Generamos atributos

        ## Farms
        self.g = np.array([(random.uniform(0, 100),
                            random.uniform(0, 100)) for k in range(0,self.n)]) # farm locations
        self.prod = np.array([random.randrange(100, 10000+1) for k in range(0,self.n)]) # farm production
        self.g_demand = np.array([random.randrange(100, 10000+1) for k in range(0,self.n)]) # farms demand of fertilizer
        self.g_capacity = copy.deepcopy(self.prod) # capacity of fertilizer
        self.prof = np.array([0 for k in range(0,self.n)]) # farm profit from fertilizer sent back from p2
        self.g_stockout = np.array([random.randrange(100, 10000+1) for k in range(0,self.n)]) # farm stockout costs

        ### Farm selection from top% production
        self.g_cand_idx = (self.prod > np.percentile(self.prod, (1-self.perc_p1)*100)).nonzero()[0]
        self.g_candidates = self.g[self.g_cand_idx]

        ## P1
        self.p1_plain = np.array([(random.uniform(0, 100),
                                   random.uniform(0, 100)) for k in range(0,self.m)])
        self.p1 = np.concatenate([self.g_candidates, self.p1_plain]) # total drying plants candidates location
        self.delta = random.uniform(0,1) # Portion of slurry converted into dried product.
        self.p1_thresh = np.array([random.randrange(50000, 100000+1) for n1 in self.p1]) # Threshold of p1s
        self.p1_capacity = np.array([random.randrange(2000, 200000+1)
                                     for k in range(0,len(self.p1))]) # capacity of slurry for p1s
        self.f1 = np.array([random.randrange(50000, 100000+1) for n1 in self.p1]) # Set up costs of p1

        ## Inyection points
        self.i = np.array([(random.uniform(0, 100),
                            random.uniform(0, 100)) for k in range(0,self.r)]) # Inyection points locations
        self.i_demand = np.array([random.randrange(12000, 1200000+1)
                                     for k in range(0,self.r)]) # demand of metane for inyection points
        self.i_capacity = np.array([random.randrange(12000, 1200000+1)
                                     for k in range(0,self.r)]) # capacity of metane for inyection points

        ### Inyection points selection from perc_p2
        self.i_cand_idx = np.random.choice(list(range(0,self.r)) ,
                                           size = math.floor(self.r*self.perc_p2), replace = False)
        self.i_candidates = self.i[self.i_cand_idx]

        ## P2
        self.p2_plain = np.array([(random.uniform(0, 100),
                                   random.uniform(0, 100)) for k in range(0,self.l)])   
        self.p2 = np.concatenate([self.i_candidates, self.p2_plain]) # total metane plants candidates location
        self.gamma1 = random.uniform(0,1) # Portion of dried product converted into metane.
        self.gamma2 = random.uniform(0,1) # Portion of dried product converted into fertilizer.
        self.p2_thresh = np.array([random.randrange(500000, 1000000+1) for n2 in self.p2]) # # Threshold of p2s
        self.p2_capacity = np.array([random.randrange(6000, 600000+1)
                                     for k in range(0,len(self.p2))]) # capacity of dried slurry for p2s
        self.f2 = np.array([random.randrange(500000, 1000000+1) for n2 in self.p2]) # Set up costs of p2
        self.p2_overstock = np.array([random.randrange(500000, 1000000+1) for n2 in self.p2]) # Overstock costs of p2

        ## Mixed attributes
        self.costs_gp1 = np.array([[eu_distance(n1,n2) for n2 in self.p1] for n1 in self.g]) # transportation costs from farms to p1
        self.costs_p1p2 = np.array([[eu_distance(n1,n2) for n2 in self.p2] for n1 in self.p1]) # transportation costs from p1 to p2
        self.costs_p2r = np.array([[eu_distance(n1,n2) for n2 in self.i] for n1 in self.p2])  # transportation costs from p2 to inyection points
        self.costs_p2g = np.array([[eu_distance(n1,n2) for n2 in self.g] for n1 in self.p2]) # transportation costs from p2 to farms



        
        

    def plot_instance(self, model=None, save=False):
        
        # Create df for plot
        # initialize data of lists.
        data_farms = {'x': [t[0] for t in self.g],
                      'y': [t[1] for t in self.g],
                      'type': ['farm']*len(self.g)}

        # Create DataFrame
        farms_df = pd.DataFrame(data_farms)
        # initialize data of lists.
        data_iny = {'x': [t[0] for t in self.i],
                      'y': [t[1] for t in self.i],
                      'type': ['iny']*len(self.i)}

        # Create DataFrame
        iny_df = pd.DataFrame(data_iny)
        
        if model is None:
            
            # initialize data of lists.
            data_p1 = {'x': [t[0] for t in self.p1],
                          'y': [t[1] for t in self.p1],
                          'type': ['p1']*len(self.p1)}

            # Create DataFrame
            p1_df = pd.DataFrame(data_p1)
            # initialize data of lists.
            data_p2 = {'x': [t[0] for t in self.p2],
                          'y': [t[1] for t in self.p2],
                          'type': ['p2']*len(self.p2)}

            # Create DataFrame
            p2_df = pd.DataFrame(data_p2)
            
            plot_df = pd.concat([farms_df,p1_df,p2_df,iny_df], ignore_index = True)
            farm_plot = px.scatter(plot_df, x="x", y="y", color_discrete_sequence=['#060606','#BF4040','#1980FB', '#FED138'],color='type', symbol="type")
            farm_plot.update_xaxes(range=[-2, 102])
            farm_plot.update_yaxes(range=[-2, 102])
            if save:
                fig_number = len([k for k in os.listdir('./figures/') if self.filename in k])
                farm_plot.write_html(f'./figures/{self.filename}_{fig_number}.html')
            else:
                return(farm_plot)
        else:
            # prepare lists
            model_vars = [var for var in model.getVars() if var.X >= 0.1] # optimize filtering
            # Create solutions df
            y1_sols_index = [int(var.VarName.split('[')[-1][:-1]) for var in model_vars if 'y1' in var.VarName]
            y2_sols_index = [int(var.VarName.split('[')[-1][:-1]) for var in model_vars if 'y2' in var.VarName]
            x1_sols = [[int(x) for x in var.VarName.split('[')[-1][:-1].split(',')]+[var.X]
                       for var in model_vars if 'x1' in var.VarName]
            x1_sols_df = pd.DataFrame(columns=['farm_idx', 'p1_idx','slry_amt'], data=x1_sols)
            x1_sols_df = x1_sols_df.style.set_caption('Amount of slurry delivered from farms to opened drying plants.')
            x2_sols = [[int(x) for x in var.VarName.split('[')[-1][:-1].split(',')]+[var.X]
                       for var in model_vars if 'x2' in var.VarName]
            x2_sols_df = pd.DataFrame(columns=['p1_idx', 'p2_idx','drslry_amt'], data=x2_sols)
            x2_sols_df = x2_sols_df.style.set_caption('Amount of dried product delivered from opened drying plants (p1) to opened metane plants (p2).')
            z1_sols = [[int(x) for x in var.VarName.split('[')[-1][:-1].split(',')]+[var.X]
                       for var in model_vars if 'z1' in var.VarName]
            z1_sols_df = pd.DataFrame(columns=['p2_idx', 'iny_idx','ch4_amt'], data=z1_sols)
            z1_sols_df = z1_sols_df.style.set_caption('Amount of metane delivered from opened metane plants (p2) to injection points.')
            z2_sols = [[int(x) for x in var.VarName.split('[')[-1][:-1].split(',')]+[var.X]
                       for var in model_vars if 'z2' in var.VarName]
            z2_sols_df = pd.DataFrame(columns=['p2_idx', 'farm_idx','fert_amt'], data=z2_sols)
            z2_sols_df = z2_sols_df.style.set_caption('Amount of fertilizer delivered from opened metane plants (p2) back to farms.')
            
            # Create df for plot
            # initialize data of lists.
            sols_p1 = [self.p1[index] for index in y1_sols_index]
            data_p1 = {'x': [t[0] for t in sols_p1],
                          'y': [t[1] for t in sols_p1],
                          'type': ['p1']*len(sols_p1)}

            # Create DataFrame
            open_p1_df = pd.DataFrame(data_p1) # opened p1s
            open_p1_df = open_p1_df.style.set_caption('Opened p1s')
            # initialize data of lists.
            sols_p2 = [self.p2[index] for index in y2_sols_index]
            data_p2 = {'x': [t[0] for t in sols_p2],
                          'y': [t[1] for t in sols_p2],
                          'type': ['p2']*len(sols_p2)}

            # Create DataFrame
            open_p2_df = pd.DataFrame(data_p2)
            open_p2_df = open_p2_df.style.set_caption('Opened p2s')
            

            plot_df = pd.concat([farms_df,open_p1_df.data,open_p2_df.data,iny_df], ignore_index = True)
            farm_plot = px.scatter(plot_df, x="x", y="y", color_discrete_sequence=['#060606','#BF4040','#1980FB', '#FED138'],color='type', symbol="type")
            farm_plot.update_xaxes(range=[-2, 102])
            farm_plot.update_yaxes(range=[-2, 102])
            
            # Marking of plants
            farm_plot.update_traces(marker = dict(size=12, opacity= 0.6),selector = dict(name='p1'))
            farm_plot.update_traces(marker = dict(size=12, opacity= 0.6),selector = dict(name='p2'))
            
            # Drawing farm lines
            
            init_list = [(self.g,self.p1),(self.p1,self.p2),
                         (self.p2,self.i),(self.p2,self.g)]
            sols_dfs = [x1_sols_df.data,x2_sols_df.data,z1_sols_df.data,z2_sols_df.data]
            col_names = [['farm_idx','p1_idx','slry_amt'],['p1_idx','p2_idx','drslry_amt'],
                         ['p2_idx','iny_idx','ch4_amt'],['p2_idx','farm_idx','fert_amt']]
            ccolors = ['#5d5a5a','#BF4040','#1980FB','#1980FB']
            legendgroups = ['farm', 'p1', 'p2', 'p2']
            ## Middle points
            # initialize data of lists.
            for (orig,dest),sols_df,names,ccolor,group in zip(init_list,sols_dfs,col_names,
                                                              ccolors,legendgroups):
                orig_x = orig[sols_df[names[0]]][:,0]
                orig_y = orig[sols_df[names[0]]][:,1]
                dest_x = dest[sols_df[names[1]]][:,0]
                dest_y = dest[sols_df[names[1]]][:,1]
                middle_data = {
                    'x': (orig_x+dest_x)/2,
                    'y': (orig_y+dest_y)/2,
                    names[2] : sols_df[names[2]]}

                # Create DataFrame
                middle_df = pd.DataFrame(middle_data)

                farm_plot.add_traces(px.scatter( # farm_plot
                    middle_df, x="x", y="y",
                    hover_data={'x':False,
                    'y':False,
                    names[2]:':.2f'}).update_traces(marker = dict(size=12, opacity= 0.0)).data)

                ## Lines
                
                
                lines_df = pd.DataFrame({'orig_x': orig_x,'orig_y': orig_y,
                                         'dest_x': dest_x,'dest_y': dest_y})
                np_lines = np.concatenate(lines_df.apply(lambda x : [
                    [x[0],x[1]],[x[2],x[3]],[None,None]],axis=1))
                lines_df = pd.DataFrame(np_lines,columns=['x','y'])
                ply_lines = list(px.line(lines_df, x='x',y='y').select_traces())
                for elem in ply_lines:
                    elem['legendgroup'] = group
                    elem['showlegend'] = False
                    elem['hovertemplate'] = None
                    elem['line']['color'] = ccolor
                farm_plot.add_traces(
                    ply_lines
                )
#                 ply_lines = {}
#                 for index, row in middle_df.iterrows():
#                     ply_lines['line_' + str(index)]=go.layout.Shape(type="line",
#                           x0=orig_x[index], 
#                           y0=orig_y[index], 
#                           x1=dest_x[index], 
#                           y1=dest_y[index],
#                           line=dict(color=ccolor,width=1.25))# color="RoyalBlue"
#                 lst_lines=tuple(ply_lines.values())
#                 farm_plot.update_layout(shapes=farm_plot.layout.shapes+lst_lines)
                
                ## Updating traces
                # Update farms traces

                d = {'farm_idx': x1_sols_df.data['farm_idx'],
                     'prod': self.prod,
                     'prof': self.prof}
                df = pd.DataFrame(d)

                new_customdatadf  = np.stack((df['farm_idx'], df['prod'], df['prof']), axis=-1)


                farm_plot.update_traces(selector = dict(name = 'farm'),
                                customdata = new_customdatadf,
                                hovertemplate = ' farm_idx: %{customdata[0]} <br> prod: %{customdata[1]:.2f} <br> prof: %{customdata[2]:.2f}')
                # Update p1 traces

                d = {'p1_idx': y1_sols_index,
                     'setup-cost': self.f1[y1_sols_index],
                     'delta': [self.delta]*len(y1_sols_index)}
                df = pd.DataFrame(d)

                new_customdatadf  = np.stack((df['p1_idx'], df['setup-cost'], df['delta']), axis=-1)


                farm_plot.update_traces(selector = dict(name = 'p1'),
                                customdata = new_customdatadf,
                                hovertemplate = ' p1_idx: %{customdata[0]} <br> setup-cost: %{customdata[1]:.2f} <br> delta: %{customdata[2]:.4f}')
                # Update p2 traces

                d = {'p2_idx': y2_sols_index,
                     'setup-cost': self.f2[y2_sols_index],
                     'gamma1': [self.gamma1]*len(y2_sols_index),
                     'gamma2': [self.gamma2]*len(y2_sols_index)}
                df = pd.DataFrame(d)

                new_customdatadf  = np.stack((df['p2_idx'], df['setup-cost'], df['gamma1'], df['gamma2']), axis=-1)


                farm_plot.update_traces(selector = dict(name = 'p2'),
                                customdata = new_customdatadf,
                                hovertemplate = ' p2_idx: %{customdata[0]} <br> setup-cost: %{customdata[1]:.2f} <br> gamma1: %{customdata[2]:.4f} <br> gamma2: %{customdata[3]:.4f}')
                # Update inyection traces

                d = {'iny_idx': list(range(self.r))}
                df = pd.DataFrame(d)

                new_customdatadf  = np.stack((df['iny_idx']), axis=-1)


                farm_plot.update_traces(selector = dict(name = 'iny'),
                                customdata = new_customdatadf,
                                hovertemplate = 'iny_idx: %{customdata}')
                
            if save:
                fig_number = len([k for k in os.listdir('./figures/') if self.filename in k])
                farm_plot.write_html(f'./figures/{self.filename}_{fig_number}.html')
            else:
                return(farm_plot,[open_p1_df,open_p2_df]+
                  [x1_sols_df,x2_sols_df,z1_sols_df,z2_sols_df]) # devolver las matrices de la solución
        
        
        
        

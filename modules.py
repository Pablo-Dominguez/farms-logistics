
from math import sqrt, ceil
import pickle
import numpy as np
import gurobipy as gp
from gurobipy import GRB


# Función para guardar una instancia
def save_instance(filename, instance): 
    """
    This function takes an object of class Instance and saves it in ./instances/filename.pkl
    """
    # instance.filename = filename
    with open(f'instances/{filename}.pkl', 'wb') as handle:
        pickle.dump(instance, handle, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"File saved in instances/{filename}.pkl")
    
def load_instance(filename):
    """
    This function loads the instance in ./instances/filename.pkl
    """
    with open(f'instances/{filename}.pkl', 'rb') as handle:
        return(pickle.load(handle))
    print("File loaded.")


def model_instance(instance,split_plants=False):
    """
    This function creates the model for the given instance. Note that an instance needs to have a filename property in order for this function to work. You can assign it as instance.filename = "some_name" or saving the instance using the save_instance function.

    Note: In gurobi, there is a benefit on leaving 'related constraints' and 'related variables' close together (hopefully, define them in contiguous chunks).
    """
    # Create model
    m = gp . Model (" model_"+instance.filename)

    # Create variables

    y1 = m . addVars (list(range(len(instance.p1))), vtype = GRB.BINARY , name ="y1")
    x1 = m . addVars (list(range(instance.n)), list(range(len(instance.p1))), vtype = GRB.CONTINUOUS , name ="x1")
    y2 = m . addVars (list(range(len(instance.p2))), vtype = GRB.BINARY , name ="y2")
    x2 = m . addVars (list(range(len(instance.p1))), list(range(len(instance.p2))), vtype = GRB.CONTINUOUS , name ="x2")
    z1 = m . addVars (list(range(len(instance.p2))), list(range(instance.r)), vtype = GRB.CONTINUOUS , name ="z1")
    z2 = m . addVars (list(range(len(instance.p2))), list(range(instance.n)), vtype = GRB.CONTINUOUS , name ="z2")

    # Objective function
    goal = gp.LinExpr()

    ## Set up costs
    goal.addTerms([instance.f1]*instance.n, y1.values())
    goal.addTerms([instance.f2]*instance.n, y2.values())

    ## Distribution costs
    cost1 = gp.LinExpr((instance.costs_gp1[i,j],x1[i,j]) for i in range(instance.n) for j in range(len(instance.p1)))
    cost2 = gp.LinExpr((instance.costs_p1p2[j,k],x2[j,k]) for j in range(len(instance.p1)) for k in range(len(instance.p2)))
    cost3 = gp.LinExpr((instance.costs_p2r[k,s],z1[k,s]) for k in range(len(instance.p2)) for s in range(instance.r))
    cost4 = gp.LinExpr((instance.costs_p2g[k,i],z2[k,i]) for k in range(len(instance.p2)) for i in range(instance.n))


    ## Set objective
    final_goal = gp.quicksum([goal,cost1,cost2,cost3,cost4])
    m . setObjective ( final_goal, GRB . MINIMIZE )

    # Add constraints

    ## Desde las granjas se envía todo lo que se produce
    m . addConstrs(((gp.quicksum(x1[i,j] for j in range(len(instance.p1)))) == instance.prod[i] for i in range(instance.n)), name='farms-flow')
    ## Lo que manda una granja a una p1 no puede ser mayor que la capacidad de la misma
    m . addConstrs(((gp.quicksum(x1[i,j] for i in range(instance.n))) <= (instance.total_prod * y1[j]) for j in range(len(instance.p1))), name='p1-capacity')
    # Se manda a p2 todo lo que llega a p1, escalado por delta
    m . addConstrs(((gp.quicksum(x2[j,k] for k in range(len(instance.p2)))) ==
                    (gp.quicksum(instance.delta * x1[i,j] for i in range(instance.n))) for j in range(len(instance.p1))), name='p1-flow')
    # A una p2 como mucho puede mandarse la capacidad de la p2
    m . addConstrs(((gp.quicksum(x2[j,k] for j in range(len(instance.p1)))) <= (instance.delta*instance.total_prod* y2[k]) for k in range(len(instance.p2))), name='p2-capacity')
    # Lo que se manda a los puntos de inyección es lo que llega a p2, escalado por gamma1
    m . addConstrs(((gp.quicksum(z1[k,s] for s in range(instance.r))) ==
                    (gp.quicksum(instance.gamma1 * x2[j,k] for j in range(len(instance.p1)))) for k in range(len(instance.p2))), name='p2r-flow')
    # El fertilizante que se manda a las granjas es lo que llega a p2, escalado por gamma2
    m . addConstrs(((gp.quicksum(z2[k,i] for i in range(instance.n))) ==
                    (gp.quicksum(instance.gamma2 * x2[j,k] for j in range(len(instance.p1)))) for k in range(len(instance.p2))), name='p2g-flow')
    if split_plants:
        # No permitimos que haya p1 y p2 en el mismo lugar.
        m . addConstrs((y1[j]+y2[j] <= 1 for j in range(len(instance.p2))), name='split-plants')

    return(m)

def execute_model(model, instance):
    """
    This function runs and stores the model for the given instance.
    """
    model.write(f"models/model_{instance.filename}.lp")
    model = gp.read(f"models/model_{instance.filename}.lp")
    try:
        model.read(f"models/model_{instance.filename}.sol")
    except:
        pass
    model.optimize()
    model.write(f"models/model_{instance.filename}.sol")
    return(model)

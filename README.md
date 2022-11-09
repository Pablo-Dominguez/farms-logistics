# Farms Logistics

## instance_class.py

This file contains the constructor of the class `Instance(n,m,l,r)`. This class has the following properties:

- Initial values:
 - `Instance.n`: number of farms of the instance.
 - `Instance.m`: total number of drying plants (p1). Note that since it is assumed that every farm is potentially a location for a drying plant, n $\leq$ m.
 - `Instance.l`: number of metane production plants (p2).
 - `Instance.r`: number of inyection points to the pipeline metane network. Similarly, since every inyection point is at the same time considered a potential location for a p2 plant, r $\leq$ l.
 - `Instance.seed`: seed used to generate randomness for the instance properties. It can be given as an optional argument when creating the instance `Instance(10,12,7,5,seed=35)`.
 - `Instance.filename`: filename to store the instance. This property is defined as `None` initially, and is set once the instance is passed through the function `save_instace`.

- Locations. Points randomly generated in the square [0,100]x[0,100].
 - `Instance.g`: location of the farms.
 - `Instance.p1_plain`: locations of the p1 plants that are not farms.
 - `Instance.p1`: complete location of the p1 plants candidates.
 - `Instance.i`: location of the inyection points.
 - `Instance.p2_plain`: locations of the p2 plants that are not inyection points.
 - `Instance.p2`: complete location of the p2 plants candidates.
- Slurry variables.
 - `Instance.prod`: Slurry production of the farms. Randomly generated between 100 and 10000.
 - `Instance.prof`: Unit benefit per fertilizer received in each farm. Currently set to 0.
- Costs. Set-up costs are being randomly generated between 50000 and 100000. Transportation costs are set as the scaled euclidean distance yielded by the function `eu_distance`.
 - `Instance.f1`: Set-up costs for drying plants.
 - `Instance.f2`: Set-up costs for production plants.
 - `Instance.costs_gp1`: `numpy.array` containing the unit transportation costs of slurry from farms to drying plants. The array dimensions are n x m.
 - `Instance.costs_p1p2`: `numpy.array` containing the unit transportation cost of dried product from drying plants to metane production plants. The array dimensions are m x l.
 - `Instance.costs_p2r`: `numpy.array` containing the unit transportation cost of metane from metane production plants to injection points. The array dimensions are l x r.
 - `Instance.costs_p2g`: `numpy.array` containing the unit transportation cost of waste from metane production plants to farms. The array dimensions are l x n.
- Portion Production Weights. Randomly generated between 0 and 1.
 - `Instance.delta`: Portion of slurry converted into dried product.
 - `Instance.gamma1`: Portion of dried product converted into metane.
 - `Instance.gamma2`: Portion of dried product converted into fertilizer.
- Capacity.
 - `Instance.capacity`: Capacity of fertilizer for each farm. Currently set as a copy of the `Instance.prod` property.

 ## modules.py

 This file contains some useful functions for the modeling process. Please refer to `generation/Guide.ipynb` for detailed use of these functions.

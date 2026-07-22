import numpy as np 
import os 
import pandas as pd 

def generate_data(stops = 20 , clt = 20.00 , clg = 20.00):
    
    np.random.seed(42)
    lats = clt + np.random.uniform( -0.03,0.03,size = stops)
    longs = clg + np.random.uniform(-0.03,0.03,size = stops)
    demands = np.random.randint(1,5,size = stops)

    data = []
    data.append({"id" : "DEPOT" ,
                 "name" : "Central",
                  "lat" : clt,
                   "long" : clg,
                   "demand" : 0})
    

    for i in range(stops) : 
        data.append({
            "id" : {i+1},
            "name" : f"Customer_{i+1}",
             "lat" : round(lats[i],6),
             "long" : round(longs[i],6) ,
             "demand" : demands[i]
        })       
    
    
    return pd.DataFrame(data) 



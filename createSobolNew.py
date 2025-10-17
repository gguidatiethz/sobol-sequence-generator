from __future__ import print_function, absolute_import, division
import pandas as pd
import numpy as np
from sobol_lib import sobolSequence



def createSobolData(n,year,file_input,file_output):
    """
    This is the main function to create the sobol distribution input data
    
    It is a simplified version of the original procedure that is extensively using
    Swiss historical data. 
   
    Sobol sequences are applied to a variation of population and gdp, and to 
    an arbitrary number of quantities such as installation costs or import prices.
    The evolution of said quantities from the base year 2025 to a future year
    can be controlled in two ways, (1) by prescribing an annual variation, or 
    (2) by prescribing the value in a future reference year, here 2050.
    
    Other parameters such as base electricity demand or process heat demand are
    scaled on population or gdp, i.e. their variation follows the one of population
    and gdp. Besides the variation they can be scaled over the years by prescibing
    an annual variation.


    name	           dim	    ref_year ref_value var_min var_max fut_year fut_min fut_max link
    population	   none     2025	  1	        0.005	0.01   2050	    -1	    -1	    none
    gdp	           none	    2025	  1	        0.02  	0.04   2050	    -1	    -1	    none
    c_inv	       PV	    2025	  2000	    -1	    -1	   2050	    800	    1600  	free
    c_inv	       WIND	    2025	  3000	    -0.01  -0.02	   2050	    -1 	    -1   	free
    end_uses_demand_year	('ELECTRICITY', 'HOUSEHOLDS')	2025	8600	0	0	2050	-1	-1	population
end_uses_demand_year	('ELECTRICITY', 'SERVICES')	2025	5600	0	0	2050	-1	-1	population

    Explanation
    -----------
    
    - Population is varied assuming an annual growth rate between 0.5% and 1%
    - gdp is varied assuming an annual growth rate between 2% and 4%
    - The investment cost of PV is 2000 in 2025 and is assumed to be 
      between 800 and 1600 in 2050. It is "free", i.e. not linked to population or gdp
    - The investment cost of wind is 3000 in 2025 and is assumed to decrease 
      between -1% and -2% per year. It is "free", i.e. not linked to population or gdp


    ...

    Attributes
    ----------
    n : int
        number of runs
    year : int
        year of the simulation (2020, 2030, 2040 or 2050)
    file_input : str
        name of csv file with sobol parameters (if not in the same file it should include the location, default '/input/sobolParameters.csv'), it includes the variable names and their min and max so that the distribition can be created
    file_output : str
        name of csv to save the sobol distribution input data (if not in the same file it should include the location, default '/input/sobolParameters.csv')
        


    """

    inputs = pd.read_csv(file_input) 
    
    
    seed = 1
    # determine number of lines
    dim =  len(inputs)
    
    # determine number of lines with variables that do not depend on population or gdp
    # only those are varied independently with a sobol sequence
    dim_sobol = 2       # This accounts for the variation of population and gdp
    for i in range(dim): 
        if inputs.loc[i,'link'] == 'free': 
            dim_sobol = dim_sobol + 1
        
    print('Total number of variables:       ', dim)
    print('Number of independent variables: ', dim_sobol)
    
       
    sobol = sobolSequence(dim_sobol,n,seed)
    
    # create the dataframe with the sobol distribution
    index_sobol =['s'+item for item in sobol[:,0].astype(int).astype(str)]
    col_sobol=['pop','gdp']+['var'+item for item in np.arange(2,dim_sobol,1).astype(int).astype(str)]
    
    sobol_df = pd.DataFrame(data=sobol[:,1:], index=index_sobol, columns=col_sobol)
 
    
    # Since more than one variable can have the same sobol distribution, the columns
    # in the distribution dataframe dont necesarily match those in the sobol_df
    # A reference case s0 is added for back-compatibility
    dist_df = pd.DataFrame(index=['var','dim','s0']+index_sobol)


    # First create the sobol sequences for population and gdp
    for i in range(dim):
        if inputs.loc[i,'name'] == 'population':
            minvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_min'], year - inputs.loc[i,'ref_year'] )
            maxvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_max'], year - inputs.loc[i,'ref_year'] )
            dist_df.loc[:,col_sobol[0]] = (minvalue + sobol_df.loc[:,col_sobol[0]] * (maxvalue - minvalue)) / inputs.loc[i,'ref_value']
            dist_df.loc['var',col_sobol[0]] = inputs.loc[i,'name']
            dist_df.loc['dim',col_sobol[0]] = 'none'
        if inputs.loc[i,'name'] == 'gdp':
            minvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_min'], year - inputs.loc[i,'ref_year'] )
            maxvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_max'], year - inputs.loc[i,'ref_year'] )
            dist_df.loc[:,col_sobol[1]] = (minvalue + sobol_df.loc[:,col_sobol[1]] * (maxvalue - minvalue)) / inputs.loc[i,'ref_value']
            dist_df.loc['var',col_sobol[1]] = inputs.loc[i,'name']
            dist_df.loc['dim',col_sobol[1]] = 'none'

    

    # Then compute the cases where a sobol sequence is applied
    i_sobol = 2
    for i in range(dim):
        if inputs.loc[i,'link'] == 'free':
            print(inputs.loc[i,'name'],inputs.loc[i,'dim'])
            if inputs.loc[i,'var_min'] == -1:
                minvalue = inputs.loc[i,'ref_value'] + (year - inputs.loc[i,'ref_year']) / (inputs.loc[i,'fut_year'] - inputs.loc[i,'ref_year']) * (inputs.loc[i,'fut_min'] - inputs.loc[i,'ref_value'] )
                maxvalue = inputs.loc[i,'ref_value'] + (year - inputs.loc[i,'ref_year']) / (inputs.loc[i,'fut_year'] - inputs.loc[i,'ref_year']) * (inputs.loc[i,'fut_max'] - inputs.loc[i,'ref_value'] )
            else:
                minvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_min'], year - inputs.loc[i,'ref_year'] )
                maxvalue = inputs.loc[i,'ref_value'] * pow(1+inputs.loc[i,'var_max'], year - inputs.loc[i,'ref_year'] )

            dim_mult = list(inputs.iloc[i].dim.split(";"))
            for j in range(len(dim_mult)):
                dist_df.loc[:,'var'+str(i)+'-'+str(j)] = minvalue + sobol_df.loc[:,'var'+str(i_sobol)] * (maxvalue - minvalue)
                dist_df.loc['var','var'+str(i)+'-'+str(j)] = inputs.loc[i,'name']
                dist_df.loc['dim','var'+str(i)+'-'+str(j)] = dim_mult[j]
            i_sobol = i_sobol + 1

    # Then compute the cases where a a variable is linked to population development
    # No new Sobol sequence is required, it varies with population
    for i in range(dim):
        if inputs.loc[i,'link'] == 'population':
            print(inputs.loc[i,'name'],inputs.loc[i,'dim'])
            value = inputs.loc[i,'ref_value'] * pow(1+0.5*(inputs.loc[i,'var_min']+inputs.loc[i,'var_max']), year - inputs.loc[i,'ref_year'] )
            dim_mult = list(inputs.iloc[i].dim.split(";"))
            for j in range(len(dim_mult)):
                dist_df.loc[index_sobol,'var'+str(i)+'-'+str(j)] = value * dist_df.loc[index_sobol,'pop'] 
                dist_df.loc['var','var'+str(i)+'-'+str(j)] = inputs.loc[i,'name']
                dist_df.loc['dim','var'+str(i)+'-'+str(j)] = dim_mult[j]
            i_sobol = i_sobol + 1

    # And finally the cases where a a variable is linked to gdp development
    # No new Sobol sequence is required, it varies with gdp
    for i in range(dim):
        if inputs.loc[i,'link'] == 'gdp':
            print(inputs.loc[i,'name'],inputs.loc[i,'dim'])
            value = inputs.loc[i,'ref_value'] * pow(1+0.5*(inputs.loc[i,'var_min']+inputs.loc[i,'var_max']), year - inputs.loc[i,'ref_year'] )
            dim_mult = list(inputs.iloc[i].dim.split(";"))
            for j in range(len(dim_mult)):
                dist_df.loc[index_sobol,'var'+str(i)+'-'+str(j)] = value * dist_df.loc[index_sobol,'gdp'] 
                dist_df.loc['var','var'+str(i)+'-'+str(j)] = inputs.loc[i,'name']
                dist_df.loc['dim','var'+str(i)+'-'+str(j)] = dim_mult[j]
            i_sobol = i_sobol + 1

    # For back-compatibility reasons a row s0 is inserted that is identical to s1    
    dist_df.loc['s0',:] = dist_df.loc['s1',:]
    dist_df.to_csv(file_output)                
    return dist_df



    
    
def main():
    
# =============================================================================
#  These are the parameters to be modified to create the sobol inputs
    file_input = 'sobolParametersNew.csv'
    n= 100
    year_run = 2050
    file_output = '../sobolDistribution'+'_'+str(year_run)+'_'+str(n)+'.csv' 
# =============================================================================
  
    # Create sobol sequence
              
    
    createSobolData(n,year_run,file_input,file_output)
    print ("File "+file_output+' succesfully created')
    
if __name__ == '__main__':
    main()
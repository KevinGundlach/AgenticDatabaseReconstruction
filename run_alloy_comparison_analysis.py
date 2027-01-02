import os 
from pathlib import Path 
import json 
from enum import StrEnum
import pandas 
import math 

class AlloyCompositionUnit(StrEnum):
    UNKNOWN_PCT = '%'
    WEIGHT_PCT = 'wt%'
    ATOMIC_PCT = 'at%'
    PPM = 'ppm'
    ATOMIC_RATIO = 'atomic_ratio' 


# All units found for the alloy compositions in the enrichment files.
STANDARDIZED_UNIT_MAP = {

    '%': AlloyCompositionUnit.UNKNOWN_PCT,
    'pct': AlloyCompositionUnit.UNKNOWN_PCT,
    
    '% wt': AlloyCompositionUnit.WEIGHT_PCT,
    'weight %': AlloyCompositionUnit.WEIGHT_PCT,
    'weight percent': AlloyCompositionUnit.WEIGHT_PCT,
    'wt%': AlloyCompositionUnit.WEIGHT_PCT,
    'wt. %': AlloyCompositionUnit.WEIGHT_PCT,
    'wt.%': AlloyCompositionUnit.WEIGHT_PCT,
    'mass %': AlloyCompositionUnit.WEIGHT_PCT,
    'w/o': AlloyCompositionUnit.WEIGHT_PCT,

    'at%': AlloyCompositionUnit.ATOMIC_PCT,
    'at.%': AlloyCompositionUnit.ATOMIC_PCT,
    'atom %': AlloyCompositionUnit.ATOMIC_PCT,

    'ppm': AlloyCompositionUnit.PPM,

    'nominal atomic-ratio coefficient': AlloyCompositionUnit.ATOMIC_RATIO,
    'nominal equiatomic formula coefficient': AlloyCompositionUnit.ATOMIC_RATIO,
    'nominal formula coefficient': AlloyCompositionUnit.ATOMIC_RATIO,
}

CRA_ELEMENTS = set("Fe Cr Ni Mo W N Nb C Si Mn Cu P S Al V Ta Re Ce Ti Co B Mg Y Gd".split())

# Taken From: CIAAW Abridged Standard Atomic Weights 2024
ATOMIC_WEIGHTS = {
    "H": 1.0080, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81,
    "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998, "Ne": 20.180,
    "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974,
    "S": 32.06, "Cl": 35.45, "Ar": 39.95, "K": 39.098, "Ca": 40.078,
    "Sc": 44.956, "Ti": 47.867, "V": 50.942, "Cr": 51.996, "Mn": 54.938,
    "Fe": 55.845, "Co": 58.933, "Ni": 58.693, "Cu": 63.546, "Zn": 65.38,
    "Ga": 69.723, "Ge": 72.630, "As": 74.922, "Se": 78.971, "Br": 79.904,
    "Kr": 83.798, "Rb": 85.468, "Sr": 87.62, "Y": 88.906, "Zr": 91.222,
    "Nb": 92.906, "Mo": 95.95, "Ru": 101.07, "Rh": 102.91, "Pd": 106.42,
    "Ag": 107.87, "Cd": 112.41, "In": 114.82, "Sn": 118.71, "Sb": 121.76,
    "Te": 127.60, "I": 126.90, "Xe": 131.29, "Cs": 132.91, "Ba": 137.33,
    "La": 138.91, "Ce": 140.12, "Pr": 140.91, "Nd": 144.24, "Sm": 150.36,
    "Eu": 151.96, "Gd": 157.25, "Tb": 158.93, "Dy": 162.50, "Ho": 164.93,
    "Er": 167.26, "Tm": 168.93, "Yb": 173.05, "Lu": 174.97, "Hf": 178.49,
    "Ta": 180.95, "W": 183.84, "Re": 186.21, "Os": 190.23, "Ir": 192.22,
    "Pt": 195.08, "Au": 196.97, "Hg": 200.59, "Tl": 204.38, "Pb": 207.2,
    "Bi": 208.98, "Th": 232.04, "Pa": 231.04, "U": 238.03,
}


def load_enriched_observations():    
    with open("experiments_matched_combined.json", encoding="utf-8") as f:
        return json.load(f)


def load_cra_records():
    dataframe = pandas.read_csv('citrine_database/pitting_potential_complete.csv', keep_default_na=False)
    records = dataframe.to_dict(orient='records')
    return records
 

def get_unit(component):
    amount = component['amount']
    if isinstance(amount, dict) and 'unit' in amount:
        return amount['unit']
    else:
        return None 


def get_value(component):
    amount = component['amount']
    if amount == 'balance':
        return 'balance'
    elif isinstance(amount, dict) and 'value' in amount:
        return amount['value']
    else:
        return None
    

def standardize_alloy_units(experiments):

    for exp in experiments:
         alloy_composition = exp['alloy']['composition']
         for component in alloy_composition:
            amount = component['amount']
            if isinstance(amount, dict) and 'unit' in amount:
                amount['unit'] = STANDARDIZED_UNIT_MAP[amount['unit']]

    return experiments


def get_unit_combination(alloy):

    combination = set()

    for component in alloy['composition']:
    
        unit = get_unit(component)

        if unit is not None:
            combination.add(unit.name)

    combination = tuple(sorted(combination))
    return combination


def get_alloy_unit_archetype(alloy):
    
    combination = get_unit_combination(alloy)

    # According to the report, these are the only combinations of units seen in the experiments:
    # ()
    # ('ATOMIC_PCT',)
    # ('ATOMIC_RATIO',)
    # ('PPM', 'UNKNOWN_PCT')
    # ('PPM', 'WEIGHT_PCT')
    # ('UNKNOWN_PCT',)
    # ('UNKNOWN_PCT', 'WEIGHT_PCT')
    # ('WEIGHT_PCT',)    

    # Converting from ATOMIC_PCT or ATOMIC_RATIO to WEIGHT_PCT
    # requires a weighted sum over all the components, which in turn 
    # requires *all* components to be successfully extracted. 
    # That's not always the case.

    # Since PPM is assumed to be by weight, and we assume UNKNOWN_PCT
    # to be WEIGHT_PCT already, incompletely extracted records for those
    # are less of a hassle.

    if 'ATOMIC_PCT' in combination or 'ATOMIC_RATIO' in combination:
        return AlloyCompositionUnit.ATOMIC_PCT
    else:
        return AlloyCompositionUnit.WEIGHT_PCT


def get_balance_element(alloy):

    composition = alloy["composition"]
    material_class = alloy["material_class"]

    for component in composition:
        if component["amount"] == "balance":
            return component["element_symbol"]

    if material_class == "Fe Alloy":
        return 'Fe'

    if material_class == "Al Alloy":
        return 'Al'

    return None


def is_numeric(value):

    if value is None:
        return False 

    if isinstance(value, (int, float)):
        return math.isfinite(value)

    if isinstance(value, str):
        try:
            return math.isfinite(float(value))
        except ValueError:
            return False 

    return False 


def print_unstandardized_experiment_alloy_analysis(experiments):
    
    print(" === Unstandardized Experiment Alloy Analysis ===") 

    print("Number of experiments loaded:", len(experiments))

    # These are used to create the STANDARDIZED_UNIT_MAP
    print("Raw Unstandardized Alloy Composition Units:") 
    print(sorted(set([
        get_unit(c) 
        for exp in experiments 
        for c in exp['alloy']['composition'] 
        if get_unit(c) is not None 
    ])))        

    print()


def print_standardized_experiment_alloy_analysis(experiments):

    print(" === Standardized Experiment Alloy Analysis ===") 

    combinations = sorted(set(get_unit_combination(exp['alloy']) for exp in experiments))

    # Good. No experiments seem to mix ATOMIC_PCT or ATOMIC_RATIO with other units.
    # That would have complicated things.
    print("Unit combinations found in alloys:")
    print("\n".join([repr(c) for c in combinations]))


    # 356 experiments labeled 'Fe Alloy'    
    print("Number of experiments with material_class = 'Fe Alloy':", len([
        exp for exp in experiments
        if exp['alloy']['material_class'] == 'Fe Alloy'
    ]))

    # Sanity check: None of them explicitly list a balance element different than 'Fe'
    # Should be 0. 
    print("Number of experiments with mismatching balance (Fe Alloy):", len([
        exp for exp in experiments
        if exp['alloy']['material_class'] == 'Fe Alloy'
        and get_balance_element(exp['alloy']) != 'Fe'
    ]))

    # 63 experiments labeled 'Al Alloy'
    print("Number of experiments with material_class = 'Al Alloy':", len([
        exp for exp in experiments
        if exp['alloy']['material_class'] == 'Al Alloy'
    ])) 

    # Sanity check: None of them explicitly list a balance element different than 'Al'
    # Should be 0.
    print("Number of experiments with mismatching balance (Al Alloy):", len([
        exp for exp in experiments
        if exp['alloy']['material_class'] == 'Al Alloy'
        and get_balance_element(exp['alloy']) != 'Al'
    ])) 


    # 3319 alloy components in total
    print("Total number of alloy components:", len([
        c for exp in experiments for c in exp['alloy']['composition']
    ]))

    # 426. That's a lot. Almost 13%. 
    # Actually, many of these could be a balance element.
    print("Total number of alloy components with null values:", len([
        c for exp in experiments for c in exp['alloy']['composition']
        if get_value(c) is None 
    ]))

    # 88 experiments have *more than one* non-numeric value! That's pretty bad.
    # Over 15% of them.
    print("Number of experiments with more than one non-numeric alloy component value:", len([
        exp for exp in experiments
        if len([c for c in exp['alloy']['composition'] if not is_numeric(get_value(c))]) > 1
    ]))

    # 1346 have UNKNOWN_PCT as their unit.
    # That's 40%
    print("Total number of UNKNOWN_PCT alloy components:", len([
        c for exp in experiments for c in exp['alloy']['composition']
        if get_unit(c) == AlloyCompositionUnit.UNKNOWN_PCT
    ]))

    # How many experiments have UNKNOWN_PCT components?
    # There are 250, out of 577. That's about 43%.
    print("Number of experiments with UNKNOWN_PCT alloy components:", len([
        exp for exp in experiments
        if any(get_unit(c) == AlloyCompositionUnit.UNKNOWN_PCT for c in exp['alloy']['composition']) 
    ]))

    # Huh... 426 components with null values. (68 of which even have units)
    print("Number of alloy components with null values:", len([
        exp for exp in experiments
        for c in exp['alloy']['composition']
        if  get_value(c) is None 
    ]))

    # Cb, O, and Pb
    # Cb is "Columbium" - the old name for Niobium 
    print("Elements seen in alloys *not* part of CRA:", sorted(set([
        c['element_symbol'] for exp in experiments
        for c in exp['alloy']['composition']
        if c['element_symbol'] not in CRA_ELEMENTS
    ])))

    # Curious. 15 experiments use this "Columbium". 
    print("Number of experiments with Cb:", len([
        exp for exp in experiments
        if any(c['element_symbol'] == 'Cb' for c in exp['alloy']['composition'])
    ]))

    print()

def main():

    experiments = load_enriched_observations()
    print_unstandardized_experiment_alloy_analysis(experiments)
    
    experiments = standardize_alloy_units(experiments)
    print_standardized_experiment_alloy_analysis(experiments)

    print(" ==== CRA Record Analysis ==== ")

    known_citrine_numbers = set(exp['citrine_no'] for exp in experiments)
    cra_records = [rec for rec in load_cra_records() if rec['No.'] in known_citrine_numbers]
    cra_by_rownum = {rec['No.']: rec for rec in cra_records}

    # Should be 577. 
    # Ignoring those which don't match up to ADR experiments.
    print("Number of CRA records loaded:", len(cra_records))

    # Only 'NA'. That's a good sign. I'll treat them as zero.
    print("All non-numeric element values among the 577 records:", set([
        repr(row[e]) for row in cra_records for e in CRA_ELEMENTS if not is_numeric(row[e])
    ]))

    print()

    print(" ==== Unconverted Comparison Analysis ==== ")

    # How many UNKNOWN_PCT values match exactly with CRA counterparts?
    print("(WIP) Number of UNKNOWN_PCT amounts that match with CRA values:", len([
        1 for exp in experiments
        for c in exp['alloy']['composition']
        if get_unit(c) == AlloyCompositionUnit.UNKNOWN_PCT and is_numeric(get_value(c))
        # and... how to match them up?
    ]))


if __name__ == "__main__":
    main()

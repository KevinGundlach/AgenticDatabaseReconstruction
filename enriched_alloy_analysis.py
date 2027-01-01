import os 
from pathlib import Path 
import json 
from enum import StrEnum

class AlloyCompositionUnit(StrEnum):
    UNKNOWN_PCT = '%'
    WEIGHT_PCT = 'wt%'
    ATOMIC_PCT = 'at%'
    PPM = 'ppm'
    ATOMIC_RATIO = 'atomic_ratio' 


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


def load_json_files(root_folder : str) -> list:

    json_files = [Path(root_folder, f) for f in os.listdir(root_folder)]
    json_files = [f for f in json_files if f.is_file() and f.suffix.lower() == '.json']

    json_documents = []

    for fname in json_files:
        with open(fname, encoding='utf-8') as fin:
            document = json.load(fin)
            json_documents.append(document)

    return json_documents


def load_enriched_observations():
    
    observation_registry_documents = load_json_files('observation_registry')
    matched_observations_documents = load_json_files('matched_observations')
    enriched_observation_documents = load_json_files('enriched_observations')

    registered_observations = [
        dict(obs, reference_number=doc['reference_number']) 
        for doc in observation_registry_documents 
        for obs in doc['observations'] 
        if obs['extraction_status'] == 'complete'
    ]    

    known_obs_ids = set(obs['observation_id'] for obs in registered_observations)

    observation_matchings = [
        dict(obs, reference_number=doc['reference_number'])
        for doc in matched_observations_documents
        for obs in doc['observations']
        if obs['observation_id'] in known_obs_ids
        and len(obs['matches']) == 1
    ]    

    citrine_numbers_to_observations = {} 
    
    for obs in observation_matchings:
        
        citrine_no = obs['matches'][0]['citrine_no']
        
        if citrine_no not in citrine_numbers_to_observations:
            citrine_numbers_to_observations[citrine_no] = []

        citrine_numbers_to_observations[citrine_no].append(obs)

    observation_matchings_filtered = []

    for obs in observation_matchings:
        citrine_no = obs['matches'][0]['citrine_no']
        if len(citrine_numbers_to_observations[citrine_no]) == 1:
            obs2 = citrine_numbers_to_observations[citrine_no][0]
            if obs['observation_id'] == obs2['observation_id']:
                observation_matchings_filtered.append(obs)
            else:
                raise RuntimeError("This shouldn't happen. Observation matched to CRA row matched to different observation.")

    select_obs_ids = set(obs['observation_id'] for obs in observation_matchings_filtered)

    enriched_observations = [
        dict(experiment, reference_number=doc['reference_number']) 
        for doc in enriched_observation_documents 
        for experiment in doc['experiments']
        if experiment['observation_id'] in select_obs_ids
    ]    

    return enriched_observations


def get_raw_alloy_units(experiments):
    
    raw_units = set()

    for experiment in experiments:
         alloy_composition = experiment['alloy']['composition']
         for component in alloy_composition:
            amount = component['amount']
            if isinstance(amount, dict) and 'unit' in amount:
                raw_units.add(amount['unit'])
                
    return raw_units
    

def standardize_alloy_units(experiments):

    standardized_unit_map = {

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


    for exp in experiments:
         alloy_composition = exp['alloy']['composition']
         for component in alloy_composition:
            amount = component['amount']
            if isinstance(amount, dict) and 'unit' in amount:
                amount['unit'] = standardized_unit_map[amount['unit']]

    return experiments


def get_unit_combination(alloy):

    combination = set()

    for component in alloy['composition']:
    
        amount = component['amount']
        
        if isinstance(amount, dict) and 'unit' in amount:
            unit = amount['unit'].name    
            combination.add(unit)

        # If the amount isn't a recognized type 
        # (null, 'balance', or a Measurement object, raise an error)
        if amount is not None and amount != 'balance' and not isinstance(amount, dict):
            raise RuntimeError("Unrecognized amount datatype.")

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



def get_unit(component):
    amount = component['amount']
    if isinstance(amount, dict) and 'unit' in amount:
        return amount['unit']
    else:
        return None 


def try_normalize_alloy(alloy, unknown_pct_as_weight=False):

    # ()
    # ('ATOMIC_PCT',)
    # ('ATOMIC_RATIO',)
    # ('PPM', 'UNKNOWN_PCT')
    # ('PPM', 'WEIGHT_PCT')
    # ('UNKNOWN_PCT',)
    # ('UNKNOWN_PCT', 'WEIGHT_PCT')
    # ('WEIGHT_PCT',)
    pass 


def main():

    experiments = load_enriched_observations()
    print("Number of experiments loaded:", len(experiments))
    
    raw_units = get_raw_alloy_units(experiments)
    print("Raw Unstandardized Alloy Composition Units:\n", sorted(raw_units))
    
    experiments = standardize_alloy_units(experiments)

    combinations = sorted(set(get_unit_combination(exp['alloy']) for exp in experiments))
    print("Unit combinations found in alloys:")
    print("\n".join([repr(c) for c in combinations]))


    # How many experiments use UNKNOWN_PCT for their alloy units?
    # There are 250. That's pretty bad.
    print("Number of experiments with alloys having UNKNOWN_PCT components:", len([
        exp for exp in experiments
        if any(get_unit(c) == AlloyCompositionUnit.UNKNOWN_PCT 
               for c in exp['alloy']['composition'])
    ]))


    # How many experiments' alloys have units that are already in (or easily 
    # convertible to) weight percent? 
    # 522. That's a good number. 
    print("Number of experiments with alloys in weight units (archetype):", len([
        exp for exp in experiments
        if get_alloy_unit_archetype(exp['alloy']) == AlloyCompositionUnit.WEIGHT_PCT
    ]))

    # How many experiments' alloys have units that are in atomic percent or 
    # atomic ratio, thereby requiring all components to be successfully extracted
    # in order to properly compute?
    # 55. Not great.
    print("Number of experiments with alloys in atomic units (archetype):", len([
        exp for exp in experiments
        if get_alloy_unit_archetype(exp['alloy']) == AlloyCompositionUnit.ATOMIC_PCT
    ]))

    # How many experiments' alloys have no units whatsoever?
    # 43. Oh dear.
    print("Number of experiments with alloys having no units at all:", len([
        exp for exp in experiments
        if get_unit_combination(exp['alloy']) == ()
    ]))

    # How many experiments have a mismatching balance element?
    # 0. That's good at least. 
    print("Number of experiments with mismatching balance?", len([
        exp for exp in experiments
        if get_balance_element(exp['alloy']) != 'Fe' and exp['alloy']['material_class'] == 'Fe Alloy'
        or get_balance_element(exp['alloy']) != 'Al' and exp['alloy']['material_class'] == 'Al Alloy'
    ]))

    # How many Fe and Al alloys are missing the Fe and Al component?

    # How many alloys have missing units?
    # How many 'Fe Alloy' or 'Al Alloy' alloys have missing Fe or Al components?
    
    # How alloys have one missing unit?
    # How many of them is it safe to assume it's a balance element?
    #   (i.e, it's an 'Fe Alloy' and 'Fe' is missing the unit, or it's an 
    #   'Al Alloy' and 'Al' is missing the unit)
    # How many otherwise (one missing unit but isn't a balance?)

    # How many alloys have more than one missing unit?

    # How many alloys have either more than one missing unit, or a missing unit 
    # that cannot be considered balance, where it's an atomic archetype?

    # How many alloys have only one component?

    # How many alloys have only one component *with missing units*?


if __name__ == "__main__":
    main()

import json
import pandas
import os 
import re
from pathlib import Path 


def load_json_files(root_folder : str) -> list:

    json_files = [Path(root_folder, f) for f in os.listdir(root_folder)]
    json_files = [f for f in json_files if f.is_file() and f.suffix.lower() == '.json']

    json_documents = []

    for fname in json_files:
        with open(fname, encoding='utf-8') as fin:
            document = json.load(fin)
            json_documents.append(document)

    return json_documents


def load_csv_file(csv_file_path : str) -> list:    
    dataframe = pandas.read_csv(csv_file_path)
    records = dataframe.to_dict(orient='records')
    return records


def load_observation_registry():

    # All papers have a corresponding json file, even those which have no observations.
    # I want to avoid counting those by accident, if I'm counting the number of papers
    # which have registered observations.
    documents = load_json_files('observation_registry')

    # The skill flags observations as 'complete', 'partial', or 'failed'.
    # Out of 2176 observations in total, all but 16 of them are 'complete'.
    # For my analysis it's probably best to just ignore these 16.
    observations = [
        dict(obs, reference_number=doc['reference_number']) 
        for doc in documents 
        for obs in doc['observations'] 
        if obs['extraction_status'] == 'complete'
    ]

    return observations

CRA_RECORDS = load_csv_file('citrine_database/pitting_potential_complete.csv')
CRA_REFERENCE_NUMBERS = set(int(row['Reference']) for row in CRA_RECORDS)
AVAILABLE_REFERENCE_NUMBERS = set(int(re.match(r'(\d+)_.*\.pdf', f)[1]) for f in os.listdir('papers'))
CRA_AVAILABLE_REFERENCE_NUMBERS = CRA_REFERENCE_NUMBERS.intersection(AVAILABLE_REFERENCE_NUMBERS)
CRA_RECORDS_AVAILABLE = [row for row in CRA_RECORDS if int(row['Reference']) in AVAILABLE_REFERENCE_NUMBERS]

OBSERVATIONS = load_observation_registry()


def print_cra_analysis():

    print("==== CRA / Paper Analysis ====")

    # How many publications were covered by Nyby, et. al. in total?
    # 85
    print("Total number of publications covered by whole CRA database: 85")

    # How many publications were covered only by the CRA pitting potential dataset (vs. the whole database)?
    # 67
    print("Total number of publications covered by CRA pitting potential dataset:", len(CRA_REFERENCE_NUMBERS))

    # How many publications were we able to download for this study?
    # 77. The remaining 8 were only available from paid sources.
    print("Total number of available publications:", len(AVAILABLE_REFERENCE_NUMBERS))

    # Of the available publications, how many are covered by just the CRA pitting potential dataset?
    # 61.
    print("Number of available publications covered by CRA:", len(CRA_AVAILABLE_REFERENCE_NUMBERS))

    # How many CRA rows are there in total?
    # 810
    print("Total number of CRA records:", len(CRA_RECORDS))

    # How many CRA rows are there just from the available papers?
    # 775
    print("Number of CRA records from available papers:", len(CRA_RECORDS_AVAILABLE))

    # A difference of 35 records. Not great esp. given such a tiny dataset as it is, but not terrible.
    print()



def print_observation_analysis():

    print("==== Observation Analysis ====")

    observations_reference_numbers = set(obs['reference_number'] for obs in OBSERVATIONS)

    # Of the 77 available papers, how many have pitting potential observations recorded?
    # 69
    print("Number of publications with registered observations:", len(observations_reference_numbers))

    # As a sanity check, does the CRA pitting potential dataset include rows 
    # whose reference numbers are outside of this set of 69? 
    cra_refnums_without_observations = CRA_AVAILABLE_REFERENCE_NUMBERS - observations_reference_numbers
    outside_cra_records = [row for row in CRA_RECORDS_AVAILABLE if row['Reference'] in cra_refnums_without_observations]

    # 33, 10, 77
    print("*** Available papers with CRA records but no observations:", cra_refnums_without_observations)
    
    # How many CRA records are there come from papers for which there are no observations registered?
    # 8. Conclusion: These pitting potentials seem to have been interpreted by the Nyby, et al. authors
    # from the potentiodynamic polarization curves given in the papers. Specific pitting potential 
    # values were not explicitly reported or plotted in these papers and so were not "registered" 
    # by the agent skill.
    print("*** Number of CRA records for these papers:", len(outside_cra_records))

    registry_refnums_without_cra = observations_reference_numbers - CRA_REFERENCE_NUMBERS

    # How many papers did my skill register pitting potential observations for, but which
    # were skipped by the CRA database?
    # 11
    print("Available papers with registered observations but no CRA records:", len(registry_refnums_without_cra))

    # Which papers were these?
    # [4, 14, 21, 23, 24, 48, 52, 53, 72, 82, 83]
    print("    ", sorted(registry_refnums_without_cra))

    # NOTE: Paper 48 is a particularly good "case study".
    # It clearly shows pitting potetnials. And the CRA database 
    # has data for it in other datasets. It seems the authors
    # simply overlooked the pitting potential data given in this paper.

    # How many registered observations are there in total?
    # 2160 
    # (Technically 2176 but I filtered out all those not flagged as 'complete' since
    #  including them would make analysis more complicated).
    print("Total number of (complete) observations:", len(OBSERVATIONS))

    common_refnums = observations_reference_numbers.intersection(CRA_REFERENCE_NUMBERS)
    observations_from_common = [obs for obs in OBSERVATIONS if obs['reference_number'] in common_refnums]
    observations_not_from_common = [obs for obs in OBSERVATIONS if obs['reference_number'] not in common_refnums]

    # How many observations are there from papers covered by the CRA pitting potential dataset?
    # 1826
    # How many observations from papers *not* covered by this dataset?
    # 334
    print("    Number of observations from CRA-covered publications:", len(observations_from_common))
    print("    Number of observations *not* from CRA_covered publications:", len(observations_not_from_common))

    print()


def main():

    print_cra_analysis()
    print_observation_analysis()




if __name__ == "__main__":
    main()
    print("Done!")

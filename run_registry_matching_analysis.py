import json
import pandas
import os 
import re
from pathlib import Path 
from evidence_analysis import print_matching_evidence_figures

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


def load_matchings(observations):

    # Don't load match objects for the incomplete observations
    # that were filtered out. I don't want to muddy my analysis
    # with those. Easier to treat them as observations that
    # never got registered in the first place.
    known_obs_ids = set(obs['observation_id'] for obs in observations)

    documents = load_json_files('matched_observations')

    observation_matchings = [
        dict(obs, reference_number=doc['reference_number'])
        for doc in documents
        for obs in doc['observations']
        if obs['observation_id'] in known_obs_ids
    ]

    return observation_matchings


def _one_to_one_matchings(matchings):

    matchings = [
        obs for obs in matchings 
        if obs['status'] == 'matched' and len(obs['matches']) == 1
    ]

    row_to_obs = {} 
    
    for row in CRA_RECORDS:
        row_to_obs[row['No.']] = []

    for obs in matchings:
        citrine_no = obs['matches'][0]['citrine_no']
        row_to_obs[citrine_no].append(obs) 

    filtered_matchings = [] 

    for obs in matchings:
        citrine_no = obs['matches'][0]['citrine_no']
        if len(row_to_obs[citrine_no]) == 1:
            obs2 = row_to_obs[citrine_no][0]
            if obs['observation_id'] != obs2['observation_id']:
                raise RuntimeError("That's odd. Observation matched to 1 row, matched to 1 *different* observation!")
            filtered_matchings.append(obs)

    return filtered_matchings


def load_experiments(one_to_one_matchings):

    observation_ids = set(obs['observation_id'] for obs in one_to_one_matchings)

    documents = load_json_files('enriched_observations')

    # To avoid calculation errors, for now only load those experiments that 
    # we're interested in - those for which we have one-to-one matchings 
    # with corresponding CRA records.

    experiments = [ 
        dict(exp, reference_number=doc['reference_number'])
        for doc in documents
        for exp in doc['experiments']
        if exp['observation_id'] in observation_ids
    ]

    return experiments


CRA_RECORDS = load_csv_file('citrine_database/pitting_potential_complete.csv')
CRA_REFERENCE_NUMBERS = set(int(row['Reference']) for row in CRA_RECORDS)
AVAILABLE_REFERENCE_NUMBERS = set(int(re.match(r'(\d+)_.*\.pdf', f)[1]) for f in os.listdir('papers'))
CRA_AVAILABLE_REFERENCE_NUMBERS = CRA_REFERENCE_NUMBERS.intersection(AVAILABLE_REFERENCE_NUMBERS)
CRA_RECORDS_AVAILABLE = [row for row in CRA_RECORDS if int(row['Reference']) in AVAILABLE_REFERENCE_NUMBERS]

OBSERVATIONS = load_observation_registry()
OBSERVATION_MATCHINGS = load_matchings(OBSERVATIONS)
MATCHED_OBSERVATIONS = [obs for obs in OBSERVATION_MATCHINGS if obs['status'] == 'matched']

ONE_TO_ONE_MATCHINGS = _one_to_one_matchings(OBSERVATION_MATCHINGS)

EXPERIMENTS = load_experiments(ONE_TO_ONE_MATCHINGS)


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
    print("    Number of observations *not* from CRA-covered publications:", len(observations_not_from_common))

    print()


def print_match_analysis():

    print("==== Match Analysis ====")

    # Just a sanity check - how many matchings are there?
    # 1826. Same as the number of observations. That's right.
    # For each observation I create a list of potentially matching CRA records.
    print("Number of match objects:", len(OBSERVATION_MATCHINGS))
    # 850 flagged as "matched"
    # 130 flagged as "ambiguous"
    # 846 flagged as "unmatched"
    # There's technically a fourth status defined by the skill - not_assessed - but it was never used. 
    print("    status='matched':", len([obs for obs in OBSERVATION_MATCHINGS if obs['status'] == 'matched']))
    print("    status='ambiguous':", len([obs for obs in OBSERVATION_MATCHINGS if obs['status'] == 'ambiguous']))
    print("    status='unmatched':", len([obs for obs in OBSERVATION_MATCHINGS if obs['status'] == 'unmatched']))
    print("    status=(not matched):", len([obs for obs in OBSERVATION_MATCHINGS if obs['status'] != 'matched']))
        

    # Obviously there should be many "unmatched" observations.     
    # There are 810 cra records (actually 775 supported by my archive).

    # 828 observations are matched to exactly one CRA record.
    print("Number of matched observations with 1 match:", 
          len([obs for obs in MATCHED_OBSERVATIONS if len(obs['matches']) == 1]))

    # 21 observations are matched to two CRA records.
    # According to Codex, this is mostly caused by duplicate records in the CRA database.
    # I spot checked a few examples and that indeed seems to be the case. 
    # I haven't checked them all though.
    print("Number of matched observations with 2 matches:", 
          len([obs for obs in MATCHED_OBSERVATIONS if len(obs['matches']) == 2]))

    # 1 observation is matched to 3 CRA records.
    print("Number of matched observations with 3 matches:", 
          len([obs for obs in MATCHED_OBSERVATIONS if len(obs['matches']) == 3]))

    print("    (sanity check for neither 1, 2, nor 3 - should be 0):", 
          len([obs for obs in MATCHED_OBSERVATIONS if len(obs['matches']) not in (1, 2, 3)]))

    # How many observations from each paper have multiple matches?
    matched_observations_multiple_paper_counts = {}
    for obs in MATCHED_OBSERVATIONS:
        if len(obs['matches']) > 1:
            reference = obs['reference_number']
            if reference in matched_observations_multiple_paper_counts:
                matched_observations_multiple_paper_counts[reference] += 1
            else:
                matched_observations_multiple_paper_counts[reference] = 1

    # This is interesting. 19 observations from paper 71 are matched to multiple CRA records. 
    # 3 observations from paper 73.
    print(r"Papers with observations having multiple matches {paper:#obs}:")
    print("   ", matched_observations_multiple_paper_counts)

    cra_to_observations = {}

    for row in CRA_RECORDS:
        cra_to_observations[row['No.']] = []

    for obs in MATCHED_OBSERVATIONS:
        for match in obs['matches']:
            cra_to_observations[match['citrine_no']].append(obs)

    # 143 CRA records in total matched to 0 observations.
    print("Number of CRA records (all) matched to 0 observations:", len([
        row for row in CRA_RECORDS if len(cra_to_observations[row['No.']]) == 0
    ])) 

    # 108 CRA records, from the available papers, matched to 0 observations.
    # This is going to need some justification.
    print("Number of CRA records (available) matched to 0 observations:", len([
        row for row in CRA_RECORDS if len(cra_to_observations[row['No.']]) == 0
        and row['Reference'] in AVAILABLE_REFERENCE_NUMBERS
    ])) 

    # Sanity check passes.
    print("   Sanity Check CRA records (unavailable) with matches, should be 0:", len([
        row for row in CRA_RECORDS if len(cra_to_observations[row['No.']]) > 0
        and row['Reference'] not in AVAILABLE_REFERENCE_NUMBERS
    ])) 

    # 622 CRA records, from the available papers, matched to 1 observations.
    # Out of 775 that's not a bad number. 
    print("Number of CRA records (available) matched to 1 observations:", len([
        row for row in CRA_RECORDS if len(cra_to_observations[row['No.']]) == 1
        and row['Reference'] in AVAILABLE_REFERENCE_NUMBERS
    ])) 

    # 45 CRA records, from the available papers, matched to more than 1 observations.
    # This requires some analysis too.
    print("Number of CRA records (available) matched to >1 observations:", len([
        row for row in CRA_RECORDS if len(cra_to_observations[row['No.']]) > 1
        and row['Reference'] in AVAILABLE_REFERENCE_NUMBERS
    ])) 

    cra_record_matches_counts = {} 

    for row in CRA_RECORDS_AVAILABLE:
        count = len(cra_to_observations[row['No.']])
        if count in cra_record_matches_counts:
            cra_record_matches_counts[count] += 1 
        else:
            cra_record_matches_counts[count] = 1

    print("(c, n): Number n of CRA records (available) matched to count c observations:")
    # E.g. (0,108) -> 108 CRA records matched to 0 observations.
    #      (1, 622) -> 622 CRA records matched to 1 observation.
    #      etc...
    # The breakdown is very surprising though!
    print("   ", sorted(cra_record_matches_counts.items()))

    # Just 577 one-to-one matchings.
    print("Number of one-to-one matchings:", len(ONE_TO_ONE_MATCHINGS))

    # Covering 50 papers.
    print("Number of publications covered by these:", len(set(
        obs['reference_number'] for obs in ONE_TO_ONE_MATCHINGS
    )))

    print()


def print_enrichment_analysis():

    print("==== Enrichment Analysis ====") 

    print("Number of loaded experiments:", len(EXPERIMENTS))

    print("Experiments with failure notes:", 
          [exp['observation_id'] for exp in EXPERIMENTS if exp['failure_notes'] != ''])

    raw_element_units = set() 
    raw_solute_units = set()

    for exp in EXPERIMENTS:

        alloy_composition = exp['alloy']['composition']

        for element in alloy_composition:
            amount = element['amount']
            if amount == 'balance':
                raw_element_units.add(amount)
            elif isinstance(amount, dict) and 'unit' in amount:
                raw_element_units.add(amount['unit'])
            elif amount is not None:
                raise RuntimeError("Unrecognized amount:", amount)

        test_solution_composition = exp['test_solution']['composition']
        for component in test_solution_composition:
            amount = component['amount']
            if isinstance(amount, dict) and 'unit' in amount:
                raw_solute_units.add(amount['unit'])
            elif amount is not None:
                raise RuntimeError("Unrecognized amount:", amount)

    print("Raw Element Units:", sorted(raw_element_units))
    print("Raw Solute Units:", sorted(raw_solute_units))

    print()

def main():

    print_cra_analysis()
    print_observation_analysis()
    print_match_analysis()
    print_enrichment_analysis()

    # Generated by Codex, so moved it to a separate file. 
    # Unsure how meaningful it is. Counts the number of times 
    # each CRA field is listed in the "evdience" section
    # of each matching link. 
    # print_matching_evidence_figures(OBSERVATION_MATCHINGS)


if __name__ == "__main__":
    main()
    print("Done!")

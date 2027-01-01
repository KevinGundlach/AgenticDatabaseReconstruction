from pathlib import Path 
import os 
import json 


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

    # Load the registered observations. Only the successful ones.
    # Out of 2176 in total only 16 are not flagged 'complete'.
    registered_observations = [
        dict(obs, reference_number=doc['reference_number']) 
        for doc in observation_registry_documents 
        for obs in doc['observations'] 
        if obs['extraction_status'] == 'complete'
    ]    

    known_obs_ids = set(obs['observation_id'] for obs in registered_observations)

    # Load the observation matchings
    # Only those that correspond to the successful registrations previously loaded.
    observation_matchings = [
        dict(obs, reference_number=doc['reference_number'])
        for doc in matched_observations_documents
        for obs in doc['observations']
        if obs['observation_id'] in known_obs_ids
        and len(obs['matches']) == 1
    ]    


    # Create a mapping of CRA numbers to corresponding observations.
    citrine_numbers_to_observations = {} 
    
    for obs in observation_matchings:
        
        citrine_no = obs['matches'][0]['citrine_no']
        
        if citrine_no not in citrine_numbers_to_observations:
            citrine_numbers_to_observations[citrine_no] = []

        citrine_numbers_to_observations[citrine_no].append(obs)

    # Get only those matching records that have a perfect one-to-one 
    # correspondence to CRA records.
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

    observation_id_to_citrine_no = {
        obs['observation_id']: obs['matches'][0]['citrine_no']
        for obs in observation_matchings_filtered
    }    

    # Load only those enrichment records that have a one-to-one mapping.
    # (It's not really possible to compare the rest to CRA).
    # Add the reference number and citrine_no to the record, so everything can be 
    # combined into a single file.
    enriched_observations = [
        dict(experiment, 
             reference_number=doc['reference_number'],
             citrine_no=observation_id_to_citrine_no[experiment['observation_id']]) 
        for doc in enriched_observation_documents 
        for experiment in doc['experiments']
        if experiment['observation_id'] in select_obs_ids
    ]    


    return enriched_observations


def main():
    
    experiments = load_enriched_observations()
    print("Number of experiments loaded:", len(experiments))

    filename = "experiments_matched_combined.json"

    # Can save with ensure_ascii=False so that escaped unicode characters show up
    # in their original form. \u00b0C to °C for example. 
    # But VSCode gives me annoying warnings about ambiguous unicode characters then.
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(experiments, f, indent=2, ensure_ascii=True)
    
    print(filename, "saved.")

if __name__ == "__main__":
    main()
import uproot
import awkward as ak
import numpy as np
import os
import json
import torch 
import pickle

# Directory containing event list text files
evtlist_dir = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/good_files"

# All event-list files
evtlist_files = [
    "MC_EvtList_20GeV.txt",
    "MC_EvtList_30GeV.txt",
    "MC_EvtList_50GeV.txt",
    "MC_EvtList_80GeV.txt",
    "MC_EvtList_100GeV.txt",
    "MC_EvtList_120GeV.txt",
    "MC_EvtList_150GeV.txt",
    "MC_EvtList_200GeV.txt",
    "MC_EvtList_250GeV.txt",
    "MC_EvtList_300GeV.txt",
]

tree_path = "rechitntupler/hits"
outdir = "./Matteo_files_to_filtered_rechits_without_presel_MC"
os.makedirs(outdir, exist_ok=True)



def load_good_events_map(txtfile):
    mapping = {}
    current_file = None
    in_event_section = False

    with open(txtfile) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            # ROOT filename
            if line.endswith(".root"):
                current_file = line
                mapping[current_file] = []
                in_event_section = False
                continue

            # Header line
            if line.startswith("Events"):
                in_event_section = True
                continue

            # Event lines
            if in_event_section:
                parts = line.split()
                if parts and parts[0].isdigit():
                    mapping[current_file].append(int(parts[0]))

    return mapping


# ---------------------------
# Process ALL energy lists
# ---------------------------

for evtlist in evtlist_files:

    full_evtlist_path = os.path.join(evtlist_dir, evtlist)
    print(f"\n==========================")
    print(f"Processing Event List: {evtlist}")
    print("==========================")

    # Load the mapping for this energy
    good_events_map = load_good_events_map(full_evtlist_path)

    files_to_process = list(good_events_map.keys())

    for file_to_read in files_to_process:

        # print("file: ", file_to_read)

        good_events = good_events_map.get(file_to_read, [])

        # print("1st", good_events)

        if not good_events:
            print(f"No good events for {file_to_read}, skipping.")
            continue

        # Convert to 0-based
        good_events = [e - 1 for e in good_events]

        # print("2nd", good_events)

        with uproot.open(file_to_read)[tree_path] as tree:
            arrays = tree.arrays(
                ["rechit_x", "rechit_y", "rechit_z",
                 "rechit_energy", "rechit_layer", "beamEnergy"],
                library="ak",
            )

        # safety check
        for idx in good_events:
            if idx < 0 or idx >= len(arrays):
                print(f"WARNING: {file_to_read}: invalid event index {idx}")

        # Filter valid ones only (avoid crash)
        good_events = [idx for idx in good_events if 0 <= idx < len(arrays)]

        # print("3rd", good_events)

        # Event slicing
        arrays = arrays[good_events]

        # Rechit layer selection
        mask = arrays.rechit_layer <= 28

        filtered_rechits = {
            "rechit_x": arrays.rechit_x[mask],
            "rechit_y": arrays.rechit_y[mask],
            "rechit_z": arrays.rechit_z[mask],
            "rechit_energy": arrays.rechit_energy[mask],
            "beamEnergy": arrays.beamEnergy,
        }

        # Save
        outname = os.path.join(
            outdir,
            os.path.basename(file_to_read).replace(".root", "") + "_rechits.npy"
        )

        np.save(outname, filtered_rechits, allow_pickle=True)
        print(f"Saved {outname}")

# Directory and tree
rechits_dir = '/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/Matteo_files_to_filtered_rechits_without_presel_MC/'

# Initialize min/max
min_vals = {"rechit_x": np.inf, "rechit_y": np.inf, "rechit_z": np.inf, "rechit_energy": np.inf}
max_vals = {"rechit_x": -np.inf, "rechit_y": -np.inf, "rechit_z": -np.inf, "rechit_energy": -np.inf}

# Loop over all files
for f in os.listdir(rechits_dir):
    filepath = os.path.join(rechits_dir, f)
    
    # Load the dict directly (no ROOT needed)
    data = np.load(filepath, allow_pickle=True).item()
    
    # Flatten jagged arrays
    x = ak.flatten(data['rechit_x'])
    y = ak.flatten(data['rechit_y'])
    z = ak.flatten(data['rechit_z'])
    e = ak.flatten(data['rechit_energy'])
    
    # Update min/max
    min_vals["rechit_x"] = min(min_vals["rechit_x"], float(ak.min(x)))
    max_vals["rechit_x"] = max(max_vals["rechit_x"], float(ak.max(x)))
    
    min_vals["rechit_y"] = min(min_vals["rechit_y"], float(ak.min(y)))
    max_vals["rechit_y"] = max(max_vals["rechit_y"], float(ak.max(y)))
    
    min_vals["rechit_z"] = min(min_vals["rechit_z"], float(ak.min(z)))
    max_vals["rechit_z"] = max(max_vals["rechit_z"], float(ak.max(z)))
    
    min_vals["rechit_energy"] = min(min_vals["rechit_energy"], float(ak.min(e)))
    max_vals["rechit_energy"] = max(max_vals["rechit_energy"], float(ak.max(e)))

# Print global min/max
print("Global minimum values:", min_vals)
print("Global maximum values:", max_vals)


import torch
import pickle
import os

output_dir = "./Matteo_files_to_torch_after_CEH_subtraction_MC/"
target_dir = os.path.join(output_dir, "targets")
os.makedirs(output_dir, exist_ok=True)
os.makedirs(target_dir, exist_ok=True)

rechits_dir = '/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/Matteo_files_to_filtered_rechits_without_presel_MC/'

# Global min/max from your previous computation
# global_min = {'rechit_x': -17.0, 'rechit_y': -18.0, 'rechit_z': 13.0, 'rechit_energy': 0.0}
# global_max = {'rechit_x': 18.0, 'rechit_y': 19.0, 'rechit_z': 153.0, 'rechit_energy': 3125.0}
global_min = min_vals
global_max = max_vals

for f in os.listdir(rechits_dir):
    filepath = os.path.join(rechits_dir, f)
    if not f.endswith(".npy"):
        continue  # skip ROOT or any other files
    
    # Load the dict directly (no ROOT needed)
    data = np.load(filepath, allow_pickle=True).item()

    base_name = os.path.basename(filepath).replace(".npy", "")
    print("Processing:", base_name)

    rechit_x = data["rechit_x"]
    rechit_y = data["rechit_y"]
    rechit_z = data["rechit_z"]
    rechit_energy = data["rechit_energy"]
    beam_energy = data["beamEnergy"]

    per_event_data = []

    for i in range(len(rechit_x)):
        hits = np.stack([
            ak.to_numpy(rechit_x[i]),
            ak.to_numpy(rechit_y[i]),
            ak.to_numpy(rechit_z[i]),
            ak.to_numpy(rechit_energy[i])
        ], axis=1).astype(np.float32)
    
        # Rescale using integer min/max
        hits[:, 0] = (hits[:, 0] - global_min['rechit_x']) / (global_max['rechit_x'] - global_min['rechit_x'])
        hits[:, 1] = (hits[:, 1] - global_min['rechit_y']) / (global_max['rechit_y'] - global_min['rechit_y'])
        hits[:, 2] = (hits[:, 2] - global_min['rechit_z']) / (global_max['rechit_z'] - global_min['rechit_z'])
        hits[:, 3] = (hits[:, 3] - global_min['rechit_energy']) / (global_max['rechit_energy'] - global_min['rechit_energy'])
    
        hits_tensor = torch.tensor(hits, dtype=torch.float32)
        per_event_data.append(hits_tensor)

    # save per-event hit info as .pt
    torch.save(per_event_data, os.path.join(output_dir, f"{base_name}.pt"))

    # save beam energies as pickle in subfolder
    # beamE_list = beam_energy.to_list()
    with open(os.path.join(target_dir, f"{base_name}_trueE_target.pickle"), "wb") as pkl_file:
        pickle.dump(beam_energy, pkl_file)

    print(f"Saved {base_name}.pt and {base_name}_trueE_target.pickle in targets/")
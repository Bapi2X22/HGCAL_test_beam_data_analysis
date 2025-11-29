import re

def get_energy_from_filename(fname):
    m = re.search(r"(\d+)GeV", fname)
    return int(m.group(1)) if m else None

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

# def skim_root_file(input_root, good_events, output_root):
#     """
#     Skim BOTH trees while keeping all branches:
#         rechitntupler/hits
#         trackimpactntupler/impactPoints
#     """
#     trees = [
#         "rechitntupler/hits",
#         "trackimpactntupler/impactPoints",
#     ]

#     # Remove invalid indices
#     good_events = [e-1 for e in good_events if e >= 0]

#     with uproot.recreate(output_root) as fout:
#         for tree_path in trees:
#             with uproot.open(input_root)[tree_path] as tree:
#                 arrays = tree.arrays(library="ak")

#             # Filter valid events
#             valid = [e for e in good_events if e < len(arrays)]
#             sliced = arrays[valid]

#             fout[tree_path] = sliced  # write sliced TTree

import ROOT
import os

def skim_root_file(input_root, good_events, output_root):
    """
    Skims both trees, preserving all branches and types.
    Keeps only selected events.
    """

    trees = [
        "rechitntupler/hits",
        "trackimpactntupler/impactPoints",
    ]

    # Deduplicate + sort event list
    good_events = sorted(set(good_events))

    # Open input file
    infile = ROOT.TFile.Open(input_root)
    if not infile or infile.IsZombie():
        print("ERROR: Cannot open", input_root)
        return

    # Create output file
    outfile = ROOT.TFile(output_root, "RECREATE")

    for tree_path in trees:
        tree = infile.Get(tree_path)
        if not tree:
            print(f"WARNING: tree missing in input: {tree_path}")
            continue

        # Make output directory for the tree
        dirname, treename = tree_path.split("/")
        outdir = outfile.mkdir(dirname)
        outdir.cd()

        # Clone empty tree
        outtree = tree.CloneTree(0)

        # Fill selected events
        for evt in good_events:
            tree.GetEntry(evt)
            outtree.Fill()

        outtree.Write()

    outfile.Close()
    infile.Close()

    print(f"Wrote skimmed file: {output_root}")


import uproot
import awkward as ak
import numpy as np
import os
import json
import re

evtlist_dir = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/good_files"

# evtlist_files = [
#     "MC_EvtList_20GeV.txt",
#     "MC_EvtList_30GeV.txt",
#     "MC_EvtList_50GeV.txt",
#     "MC_EvtList_80GeV.txt",
#     "MC_EvtList_100GeV.txt",
#     "MC_EvtList_120GeV.txt",
#     "MC_EvtList_150GeV.txt",
#     "MC_EvtList_200GeV.txt",
#     "MC_EvtList_250GeV.txt",
#     "MC_EvtList_300GeV.txt",
# ]

evtlist_files = [
    "DATA_EvtList_20GeV.txt",
    "DATA_EvtList_30GeV.txt",
    "DATA_EvtList_50GeV.txt",
    "DATA_EvtList_80GeV.txt",
    "DATA_EvtList_100GeV.txt",
    "DATA_EvtList_120GeV.txt",
    "DATA_EvtList_150GeV.txt",
    "DATA_EvtList_200GeV.txt",
    "DATA_EvtList_250GeV.txt",
    "DATA_EvtList_300GeV.txt",
]

outdir = "raw_files_good_events_DATA"
os.makedirs(outdir, exist_ok=True)

for evtlist in evtlist_files:

    energy = get_energy_from_filename(evtlist)
    print(f"\n============ Processing {energy} GeV ============")

    out_energy_dir = os.path.join(outdir, f"{energy}GeV")
    os.makedirs(out_energy_dir, exist_ok=True)

    full_evtlist_path = os.path.join(evtlist_dir, evtlist)

    # Load: { root_file_path : [good_events] }
    good_events_map = load_good_events_map(full_evtlist_path)

    # For each ROOT file listed in the txt
    for file_to_read, good_events in good_events_map.items():

        if not good_events:
            print(f"Skipping {file_to_read} — no good events.")
            continue

        # Convert event numbers to zero-based indexing
        good_events = [e - 1 for e in good_events]

        base = os.path.basename(file_to_read)
        outname = base.replace(".root", "_good.root")
        outpath = os.path.join(out_energy_dir, outname)

        print(f" → Skimming: {file_to_read}")
        print(f"      Good events: {len(good_events)}")
        print(f"      Output: {outpath}")

        skim_root_file(file_to_read, good_events, outpath)


import subprocess

merged_dir = "merged_DATA"
os.makedirs(merged_dir, exist_ok=True)

for evtlist in evtlist_files:
    energy = get_energy_from_filename(evtlist)
    in_dir = os.path.join(outdir, f"{energy}GeV")

    root_files = [os.path.join(in_dir, f) for f in os.listdir(in_dir)
                  if f.endswith("_good.root")]

    if not root_files:
        print(f"No files to merge for {energy} GeV")
        continue

    outpath = os.path.join(merged_dir, f"E_{energy}GeV.root")

    cmd = ["hadd", "-f", outpath] + root_files
    print("Merging:", " ".join(cmd))
    subprocess.run(cmd)


import uproot
import glob
import pandas as pd
from tqdm import tqdm  # progress bar

# Path to ROOT files
file_path = "/eos/cms/store/group/dpg_hgcal/tb_hgcal/2018/cern_h2_october/offline_analysis/sim_ntuples/CMSSW11_0_withAHCAL_newBeamline/FTFP_BERT_EMN/v3/electrons/"
files = glob.glob(file_path + "ntuple*.root")

# Prepare list to collect info
data_list = []

for f in tqdm(files, desc="Processing ROOT files"):
    tree_path = "rechitntupler/hits"
    try:
        with uproot.open(f)[tree_path] as tree:
            # get total number of events
            n_events = tree.num_entries

            # get pdgID of the first event
            pdgID_first = tree["pdgID"].array(entry_start=0, entry_stop=1)[0]

            # get beamEnergy of the first event
            beamEnergy_first = tree["beamEnergy"].array(entry_start=0, entry_stop=1)[0]

        data_list.append({
            "file_name": f.split("/")[-1],
            "pdgID_first_event": pdgID_first,
            "n_events": n_events,
            "beamEnergy_first_event": beamEnergy_first
        })
    except Exception as e:
        print(f"Error reading {f}: {e}")

# Convert to pandas DataFrame
df = pd.DataFrame(data_list)

# Save to CSV
df.to_csv("summary_MC_root_files.csv", index=False)
print("Saved summary_MC_root_files.csv")

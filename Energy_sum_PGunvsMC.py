import awkward as ak
import uproot
import numpy as np
import ROOT
import pickle
import os

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# --------------------------------------------------
# Helper: PKL → event-level energy sum (CORRECT)
# --------------------------------------------------
def event_energy_from_pkl_energy(energy_dict):
    """
    energy_dict[layer][event][rechit_features]

    Returns:
        numpy array of length = n_events
        (sum of rechit energy per event across ALL layers)
    """
    layers = list(energy_dict.keys())
    n_events = len(energy_dict[layers[0]])

    event_sum = np.zeros(n_events)

    for layer in layers:
        for ievt, rechits in enumerate(energy_dict[layer]):
            event_sum[ievt] += sum(2880.5 * e + 0.5 for e in rechits)

    return event_sum


# --------------------------------------------------
# Beam energies (must match PKL keys)
# --------------------------------------------------
energies = [20, 30, 50, 80, 100, 120, 150, 200, 250, 300]

# --------------------------------------------------
# Paths
# --------------------------------------------------
MC_base = "./processed_files_good_rechits_MC/merged/E_"
PKL_FILE = "layer_energy_jagged.pkl"

# Output
outroot = ROOT.TFile("SumEnergy_MC_vs_PKL.root", "RECREATE")
plot_dir = "/eos/user/b/bbapi/www/HGCAL_Data_Analysis/SumEnergy_plots_MC_vs_PKL"
os.makedirs(plot_dir, exist_ok=True)

# --------------------------------------------------
# Load PKL ONCE
# --------------------------------------------------
print("\nLoading PKL...")
with open(PKL_FILE, "rb") as f:
    pkl_data = pickle.load(f)

print(f"PKL energies available: {sorted(pkl_data.keys())}")

# --------------------------------------------------
# Loop over energies
# --------------------------------------------------
for E in energies:
    print(f"\n=== Processing {E} GeV ===")

    # --------------------------
    # MC (ROOT)
    # --------------------------
    mc_file = f"{MC_base}{E}GeV_merged.root"
    mc_tree = uproot.open(mc_file)["rechitntupler/hits"]

    mc_arr = mc_tree.arrays(
        ["rechit_energy", "rechit_layer"],
        library="ak"
    )

    mc_arr = mc_arr[mc_arr.rechit_layer <= 28]
    mc_sum = ak.sum(mc_arr.rechit_energy, axis=1).to_numpy()

    print(f"MC events  : {len(mc_sum)}")

    # --------------------------
    # PKL (THIS IS THE FIX)
    # --------------------------
    pkl_sum = event_energy_from_pkl_energy(pkl_data[E])

    print(f"PKL events : {len(pkl_sum)}")

    # --------------------------
    # Common plotting range
    # --------------------------
    raw = np.concatenate([mc_sum, pkl_sum])
    xmin, xmax = np.percentile(raw, [0.5, 99.5])

    dx = xmax - xmin
    xmin -= 0.05 * dx
    xmax += 0.05 * dx

    # --------------------------
    # Histograms
    # --------------------------
    hMC = ROOT.TH1F(
        f"hMC_{E}",
        f"Sum rechit energy {E} GeV;Energy [MIPS];Normalized entries",
        100, xmin, xmax
    )

    hPKL = ROOT.TH1F(
        f"hPKL_{E}",
        f"Sum rechit energy {E} GeV;Energy [MIPS];Normalized entries",
        100, xmin, xmax
    )

    for x in mc_sum:
        hMC.Fill(x)
    for x in pkl_sum:
        hPKL.Fill(x)

    # Normalize
    if hMC.Integral() > 0:
        hMC.Scale(1.0 / hMC.Integral())
    if hPKL.Integral() > 0:
        hPKL.Scale(1.0 / hPKL.Integral())

    # Style
    hMC.SetLineColor(ROOT.kRed)
    hMC.SetLineWidth(2)

    hPKL.SetLineColor(ROOT.kBlue)
    hPKL.SetLineWidth(2)

    # --------------------------
    # Canvas
    # --------------------------
    c = ROOT.TCanvas(f"c_{E}", "", 800, 600)
    c.SetLeftMargin(0.12)
    c.SetRightMargin(0.05)

    hMC.Draw("HIST")
    hPKL.Draw("HIST SAME")

    leg = ROOT.TLegend(0.60, 0.75, 0.88, 0.88)
    leg.SetFillStyle(0)
    leg.SetBorderSize(0)
    leg.AddEntry(hMC,  f"MC {E} GeV", "l")
    leg.AddEntry(hPKL, "PKL",         "l")
    leg.Draw()

    # Save
    png = f"{plot_dir}/SumEnergy_{E}GeV_MC_vs_PKL.png"
    pdf = f"{plot_dir}/SumEnergy_{E}GeV_MC_vs_PKL.pdf"
    c.SaveAs(png)
    c.SaveAs(pdf)

    print(f"Saved: {png}")

    outroot.cd()
    hMC.Write()
    hPKL.Write()

# --------------------------------------------------
# Close
# --------------------------------------------------
outroot.Close()

print("\nAll done.")
print(f"ROOT file : SumEnergy_MC_vs_PKL.root")
print(f"Plots in  : {plot_dir}")

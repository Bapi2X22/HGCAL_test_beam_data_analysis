import awkward as ak
import uproot
import numpy as np
import ROOT
import os

ROOT.gStyle.SetOptStat(0)

# Energies to loop over
energies = [20, 30, 50, 80, 100, 120, 150, 200, 250, 300]

# Paths
MC_base   = "./processed_files_good_rechits_MC/merged/E_"
DATA_base = "./processed_files_good_rechits_DATA/merged/E_"

# Output ROOT file (stores all histograms)
outroot = ROOT.TFile("Energy_sums_MC_DATA.root", "RECREATE")

# Directory for plots
plot_dir = "/eos/user/b/bbapi/www/HGCAL_Data_Analysis/Energy_sums_plots_Data_vs_MC"
os.makedirs(plot_dir, exist_ok=True)

# Loop over all energies
for E in energies:
    print(f"\n=== Processing {E} GeV ===")

    mc_file   = f"{MC_base}{E}GeV_merged.root"
    data_file = f"{DATA_base}{E}GeV_merged.root"

    # Load trees
    mc_tree   = uproot.open(mc_file)["rechitntupler/hits"]
    data_tree = uproot.open(data_file)["rechitntupler/hits"]

    # Read branches
    mc_arr = mc_tree.arrays(["rechit_energy", "rechit_layer"], library="ak")
    data_arr = data_tree.arrays(["rechit_energy", "rechit_layer"], library="ak")

    # Keep only layers <= 28
    mc_masked = mc_arr[mc_arr.rechit_layer <= 28]
    data_masked = data_arr[data_arr.rechit_layer <= 28]

    # Sum per event
    mc_sum = ak.sum(mc_masked.rechit_energy, axis=1).to_numpy()
    data_sum = ak.sum(data_masked.rechit_energy, axis=1).to_numpy()

    # ---------------------------
    # FIXED RANGE (tight with margin)
    # ---------------------------
    raw = np.concatenate([mc_sum, data_sum])
    xmin, xmax = np.percentile(raw, [0.5, 99.5])

    # add 5% margins on both ends
    xr = xmax - xmin
    xmin -= 0.05 * xr
    xmax += 0.05 * xr
    # ---------------------------

    # Create histograms
    hMC = ROOT.TH1F(f"hMC_{E}", f"Sum rechit energy {E} GeV;Energy[MIPS];Normalized entries", 100, xmin, xmax)
    hDATA = ROOT.TH1F(f"hDATA_{E}", f"Sum rechit energy {E} GeV;Energy[MIPS];Normalized entries", 100, xmin, xmax)

    # Fill
    for x in mc_sum:  hMC.Fill(x)
    for x in data_sum: hDATA.Fill(x)

    # Normalize
    if hMC.Integral() > 0:
        hMC.Scale(1.0 / hMC.Integral())
    if hDATA.Integral() > 0:
        hDATA.Scale(1.0 / hDATA.Integral())

    # Style
    hMC.SetLineColor(ROOT.kRed)
    hMC.SetLineWidth(2)
    hDATA.SetLineColor(ROOT.kBlue)
    hDATA.SetLineWidth(2)

    # Canvas
    c = ROOT.TCanvas(f"c_{E}", "", 800, 600)

    # FIX margins
    c.SetLeftMargin(0.12)
    c.SetRightMargin(0.05)

    # Draw histograms
    hMC.Draw("HIST")
    hDATA.Draw("HIST SAME")

    # FIX legend (no box)
    leg = ROOT.TLegend(0.60, 0.75, 0.88, 0.88)
    leg.SetFillStyle(0)    # transparent
    leg.SetBorderSize(0)   # no box
    leg.AddEntry(hDATA, "DATA", "l")
    leg.AddEntry(hMC,   "MC",   "l")
    leg.Draw()

    # Save PNG + PDF
    png_path = f"{plot_dir}/SumEnergy_{E}GeV.png"
    pdf_path = f"{plot_dir}/SumEnergy_{E}GeV.pdf"
    c.SaveAs(png_path)
    c.SaveAs(pdf_path)

    print(f"Saved: {png_path}")
    print(f"Saved: {pdf_path}")

    # Save histograms in ROOT file
    outroot.cd()
    hMC.Write()
    hDATA.Write()

# Close ROOT file
outroot.Close()
print("\nHistograms saved in Energy_sums_MC_DATA.root")
print(f"Plots saved in: {plot_dir}")


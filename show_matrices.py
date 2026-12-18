"""For each weight matrix of a model saved by grokking.py, show three panels:
  1. the matrix as a heatmap, with rows indexed by number 0..p-1,
  2. its Fourier transform over that axis (magnitudes),
  3. the norm of each row of (2): how strongly each frequency k is used.

Only W_E (input tokens) and W_U (output classes) have such an axis directly. The
other matrices are mapped into token space first, by multiplying by W_E or W_U
(see fourier_analysis.token_matrices).

Each matrix opens in its own window. By default only the query and key matrices
are shown.
Usage: python show_matrices.py [checkpoint.pt] [--only WORD ...]
"""
import argparse

import matplotlib.pyplot as plt
import torch

from fourier_analysis import token_matrices
from grokking import OneLayerTransformer


def plot_matrix(name, M, p, title_suffix=""):
    """Draw the three panels for one (p, width) matrix and print its top frequencies."""
    row_label = "output class" if name.startswith("W_U") else "input token"

    # Fourier transform down each column (over the p rows). Row k of the result
    # says how much that column varies like cos/sin(2*pi*k*x/p). The input is real,
    # so rfft keeps only frequencies 0..p//2 (the rest mirror them). The magnitude
    # combines the cos and sin parts.
    M_fft = torch.fft.rfft(M, dim=0).abs()            # (p//2 + 1, width)
    # Norm of each frequency row: how strongly frequency k is used, over all columns.
    row_norms = M_fft.norm(dim=1)                     # (p//2 + 1,)

    fig, (ax_raw, ax_fft, ax_norm) = plt.subplots(
        1, 3, figsize=(20, 7), gridspec_kw={"width_ratios": [4, 4, 1.5]})

    # 1. Raw matrix. Diverging colormap centred on zero:
    #    red = positive, blue = negative, white = 0.
    lim = M.abs().max()
    im = ax_raw.imshow(M, cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto", interpolation="nearest")
    ax_raw.set(xlabel="column", ylabel=f"{row_label} (0 to p-1)", title=name)
    fig.colorbar(im, ax=ax_raw, label="weight")

    # 2. Fourier magnitudes. Never negative, so a one-sided colormap.
    im = ax_fft.imshow(M_fft, cmap="viridis", aspect="auto", interpolation="nearest")
    ax_fft.set(xlabel="column", ylabel="frequency k", title=f"|Fourier transform over {row_label}s|")
    fig.colorbar(im, ax=ax_fft, label="magnitude")

    # 3. Row norms as horizontal bars, lined up with the heatmap's rows.
    ax_norm.barh(torch.arange(len(row_norms)), row_norms, height=0.8)
    ax_norm.set_ylim(ax_fft.get_ylim())               # same row order as the heatmap
    ax_norm.set(xlabel="row norm", ylabel="frequency k", title="Row norms")

    fig.suptitle(f"{name}   (mod {p}{title_suffix})")
    fig.tight_layout()

    # Print the frequencies with the largest norms and their share of the energy
    # (energy = norm squared).
    energy = row_norms.pow(2)
    tops = ", ".join(f"k={k} {row_norms[k]:.1f} ({energy[k] / energy.sum():.0%})"
                     for k in row_norms.argsort(descending=True)[:6].tolist())
    print(f"{name:<32} {tops}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkpoint", nargs="?", default="transformer_mod113_seed1.pt")
    ap.add_argument("--only", nargs="+", default=["queries", "keys"],
                    help="only show matrices whose name contains any of these words "
                         "(default: queries keys; use --only W_ to show all)")
    args = ap.parse_args()

    # Rebuild the model from the checkpoint.
    ckpt = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    p = ckpt["p"]
    model = OneLayerTransformer(p)
    model.load_state_dict(ckpt["state_dict"])

    print("top frequencies per matrix (k, row norm, share of energy):")
    for name, M in token_matrices(model, p).items():
        if any(word in name for word in args.only):
            plot_matrix(name, M, p, f", {args.checkpoint}")
    plt.show()                                        # opens every figure at once


if __name__ == "__main__":
    main()

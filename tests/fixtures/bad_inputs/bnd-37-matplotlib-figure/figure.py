"""Figures for bad."""
import matplotlib.pyplot as plt

from lesson_builder.figures import figure

S = "bad"


@figure(f"{S}_a")
def a():
    fig, ax = plt.subplots(figsize=(2.4, 1.8))
    ax.plot([0, 3, 0, 0], [0, 0, 4, 0], color="black")
    ax.axis("off")
    return fig

"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (3, 0), (0, 4))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    f.custom(lambda ax, c: ax.text(1, 1.2, "area = 6", fontsize=5, color=c, ha="center"),
             extent=[(0, 0), (3, 4)])
    return f

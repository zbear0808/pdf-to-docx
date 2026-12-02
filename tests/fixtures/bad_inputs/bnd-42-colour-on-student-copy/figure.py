"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (3, 0), (0, 4))
    f = Figure(width_in=2.4, height_in=1.8)
    f.custom(lambda ax, c: ax.fill([0, 3, 0], [0, 0, 4], color="#4a90d9", lw=0), extent=[(0, 0), (3, 4)])
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    return f

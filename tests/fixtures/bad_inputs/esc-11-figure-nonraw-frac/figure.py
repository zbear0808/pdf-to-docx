"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (4, 0), (1, 3))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    f.side_label(A, B, "$\frac{1}{2}x$", center=(2, 0))
    return f

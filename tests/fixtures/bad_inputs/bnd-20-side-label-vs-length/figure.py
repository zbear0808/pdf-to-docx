"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (6, 0), (0, 4))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    center = (A + B + C) / 3
    f.side_label(A, B, "3", center)
    f.side_label(A, C, "4", center)
    f.side_label(B, C, "5", center)
    return f

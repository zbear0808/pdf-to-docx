"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    O = P((0, 0))
    A, B = P((4, 0), (0, 3))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([O, A, B])
    f.label_poly([O, A, B], "OAB")
    return f

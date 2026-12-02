"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure, translate

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (3, 0), (0, 4))
    f = Figure(width_in=1.4, height_in=1.4, key_frame="union")
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    A2, B2, C2 = translate([A, B, C], (8, 0))
    f.poly([A2, B2, C2], layer="answer")
    f.label_poly([A2, B2, C2], ["A'", "B'", "C'"], layer="answer")
    return f

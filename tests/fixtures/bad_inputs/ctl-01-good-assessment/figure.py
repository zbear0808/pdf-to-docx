"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (3, 0), (0, 4))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    return f


@figure(f"{S}_b")
def b() -> Figure:
    A, B, C = P((0, 0), (3, 0), (0, 4))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    M = (B + C) / 2
    f.dots([M], layer="answer")
    f.label(M, "M", layer="answer")
    return f

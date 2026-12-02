"""Figures for bad."""
from lesson_builder.figures import Figure, P, figure

S = "bad"


@figure(f"{S}_a")
def a() -> Figure:
    A, B, C = P((0, 0), (4, 0), (1, 3))
    f = Figure(width_in=2.4, height_in=1.8)
    f.poly([A, B, C])
    f.label_poly([A, B, C], "ABC")
    f.angle_label(C, A, B, r"$88^\circ$")       # raw string: the form used 52 times in the finished units
    f.angle_label(B, A, C, "$45^\\circ$")        # doubled backslash in a normal string: used 9 times
    f.text((3.2, 2.6), "Left\nRight")            # an intended newline: used once ("Heritage\nLake")
    f.text((0.2, 2.8), "$30^\circ$")             # invalid escape only: legal Python (SyntaxWarning), never in the units
    return f

"""Figures for lesson "5.15" (lessons/5.15.yaml). Name each figure f"{S}_<item>".
Given ink (layer="given") prints on the student copy and the key; answer ink (layer="answer") is red, key only.
Assert the math before drawing. Loop: uv run lesson-builder figs <unit> -l "5.15" (0 errors, no label warnings).
Helpers: .agents/skills/lesson-builder/references/api_cheatsheet.md section 4.
"""
import numpy as np

from lesson_builder.figures import Figure, P, dilate, figure, similarity_ratio

S = '5.15'


@figure(f"{S}_example")
def example() -> Figure:
    """Placeholder: triangle ABC (given) and its image under a dilation by 2 from O (answer). Replace it."""
    O = np.array((0.0, 0.0))
    abc = P((1, 0.5), (2, 0.5), (1, 1.5))
    img = dilate(abc, 2, center=O)
    assert np.isclose(similarity_ratio(abc, img), 2)
    f = Figure(width_in=2.2, height_in=1.9)
    f.grid(0, 4, 0, 3)
    f.dots([O])
    f.label(O, "O", direction=(-1, -1))
    f.poly(abc)
    f.dots(abc)
    f.label_poly(abc, "ABC")
    f.poly(img, layer="answer")
    f.dots(img, layer="answer")
    f.label_poly(img, ["A'", "B'", "C'"], layer="answer")
    return f

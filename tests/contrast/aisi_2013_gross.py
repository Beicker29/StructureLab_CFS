"""Gross section properties of the AISI Manual 2013 against sections/: Tables I-1 (C with lips, pp. I-19, I-20) and I-4 (Z with lips,
pp. I-32 to I-34).

All the sections and properties of those pages, except the weight. Columns: section, lip and the ones of C_COLUMNS or Z_COLUMNS, in
inches and degrees. R = 0.1875 in; Z lips at 50 degrees. Page I-21 is missing in the scan. Table I-2 (joists) is not transcribed.
The Manual computes its tables with the formulas of Part I, Section 3 (p. I-17); the ones that explain a difference are used here to
check the cause, never to change a value.
"""
import math
import re
from collections.abc import Callable
from functools import cache

from cfs_design.sections import SectionProperties
from tests.contrast import report
from tests.contrast.report import IN, IN2, IN3, IN4, IN6, Example, Row

R = 0.1875
F_LINEAR = "distinta: método lineal (Manual) vs D1 (repo)"
F_CORNERS = "distinta: esquinas rectas (Manual) vs redondeadas (D1)"
F_J = "distinta: β de esquinas rectas con x̄c e Iy de la redondeada (Manual) vs D1 (repo)"

C_COLUMNS = "A Ix Sx rx Iy Sy ry x m J Cw j ro xo"
C_SECTIONS = """
12CS4x105 .885 2.20 47.5 7.91 4.65 4.27 1.45 1.39 1.05 1.64 .00808 122 6.74 5.52 -2.63
12CS4x085 .836 1.78 38.6 6.43 4.66 3.45 1.17 1.39 1.03 1.63 .00429 98.5 6.76 5.52 -2.62
12CS4x070 .800 1.47 31.9 5.31 4.66 2.84 .955 1.39 1.02 1.63 .00239 80.8 6.77 5.52 -2.62
12CS3.5x105 .885 2.09 43.8 7.29 4.57 3.07 1.17 1.21 .879 1.41 .00769 89.1 6.81 5.23 -2.23
12CS3.5x085 .836 1.69 35.6 5.93 4.58 2.48 .942 1.21 .865 1.40 .00408 71.7 6.83 5.23 -2.22
12CS3.5x070 .800 1.40 29.4 4.90 4.59 2.04 .773 1.21 .855 1.40 .00228 58.8 6.85 5.24 -2.22
12CS2.5x105 .885 1.88 36.3 6.05 4.39 1.34 .692 .843 .567 .951 .00692 40.4 7.56 4.71 -1.47
12CS2.5x085 .836 1.52 29.5 4.92 4.40 1.08 .557 .843 .555 .947 .00367 32.6 7.59 4.71 -1.46
12CS2.5x070 .800 1.26 24.4 4.06 4.41 .893 .457 .844 .546 .943 .00205 26.8 7.61 4.72 -1.45
10CS4x105 .885 1.99 31.0 6.20 3.95 4.04 1.42 1.43 1.15 1.73 .00731 81.7 5.70 5.06 -2.83
10CS4x085 .836 1.61 25.2 5.05 3.96 3.27 1.14 1.43 1.14 1.72 .00388 65.7 5.72 5.07 -2.82
10CS4x070 .800 1.33 20.9 4.17 3.97 2.69 .937 1.43 1.13 1.72 .00217 53.8 5.73 5.07 -2.81
10CS4x065 .788 1.23 19.4 3.88 3.97 2.50 .869 1.43 1.13 1.71 .00173 49.9 5.73 5.07 -2.81
10CS3.5x105 .885 1.88 28.5 5.69 3.89 2.91 1.15 1.24 .971 1.49 .00692 59.5 5.59 4.74 -2.41
10CS3.5x085 .836 1.52 23.1 4.63 3.90 2.35 .926 1.24 .957 1.48 .00367 47.8 5.61 4.74 -2.40
10CS3.5x070 .800 1.26 19.1 3.83 3.90 1.94 .759 1.24 .947 1.48 .00205 39.2 5.63 4.74 -2.39
10CS3.5x065 .788 1.17 17.8 3.56 3.91 1.80 .704 1.24 .943 1.48 .00164 36.3 5.63 4.74 -2.39
10CS2.5x105 .885 1.67 23.3 4.66 3.73 1.28 .683 .873 .632 1.02 .00615 27.0 5.78 4.15 -1.60
10CS2.5x085 .836 1.35 19.0 3.79 3.74 1.03 .550 .874 .619 1.02 .00326 21.8 5.81 4.16 -1.59
10CS2.5x070 .800 1.12 15.7 3.14 3.75 .852 .451 .874 .610 1.01 .00182 17.9 5.83 4.16 -1.59
10CS2.5x065 .788 1.04 14.6 2.92 3.75 .792 .418 .874 .607 1.01 .00146 16.6 5.84 4.17 -1.59
10CS2x105 .885 1.57 20.7 4.15 3.64 .739 .486 .687 .478 .791 .00576 16.1 6.28 3.90 -1.22
10CS2x085 .836 1.27 16.9 3.38 3.65 .601 .392 .688 .466 .788 .00306 13.0 6.32 3.90 -1.21
10CS2x070 .800 1.05 14.0 2.79 3.65 .496 .322 .689 .457 .785 .00171 10.7 6.34 3.91 -1.21
10CS2x065 .788 .971 13.0 2.60 3.66 .461 .298 .689 .454 .784 .00137 9.91 6.35 3.91 -1.21
9CS2.5x105 .885 1.57 18.1 4.02 3.40 1.24 .676 .888 .670 1.06 .00576 21.5 5.03 3.89 -1.68
9CS2.5x085 .836 1.27 14.7 3.27 3.41 1.00 .545 .889 .658 1.06 .00306 17.3 5.06 3.90 -1.67
9CS2.5x070 .800 1.05 12.2 2.71 3.41 .828 .447 .890 .648 1.05 .00171 14.2 5.09 3.90 -1.66
9CS2.5x065 .788 .971 11.3 2.52 3.42 .769 .415 .890 .645 1.05 .00137 13.1 5.09 3.90 -1.66
9CS2.5x059 .773 .881 10.3 2.29 3.42 .698 .376 .890 .641 1.05 .00102 11.9 5.10 3.90 -1.66
8CS4x105 .885 1.78 18.6 4.64 3.23 3.76 1.38 1.45 1.28 1.83 .00654 50.4 4.92 4.68 -3.06
8CS4x085 .836 1.44 15.1 3.78 3.24 3.04 1.11 1.45 1.27 1.83 .00347 40.4 4.93 4.68 -3.05
8CS4x070 .800 1.19 12.5 3.13 3.25 2.50 .913 1.45 1.26 1.82 .00194 33.1 4.94 4.68 -3.04
8CS4x065 .788 1.10 11.6 2.91 3.25 2.33 .847 1.45 1.25 1.82 .00155 30.6 4.94 4.68 -3.04
8CS4x059 .773 .999 10.6 2.65 3.25 2.11 .767 1.45 1.25 1.81 .00116 27.7 4.95 4.68 -3.03
8CS3.5x105 .885 1.67 16.9 4.23 3.18 2.71 1.12 1.27 1.09 1.59 .00615 36.7 4.66 4.31 -2.62
8CS3.5x085 .836 1.35 13.8 3.45 3.19 2.19 .904 1.27 1.07 1.58 .00326 29.5 4.68 4.31 -2.61
8CS3.5x070 .800 1.12 11.4 2.85 3.20 1.81 .741 1.27 1.06 1.58 .00182 24.1 4.69 4.32 -2.60
8CS3.5x065 .788 1.04 10.6 2.65 3.20 1.68 .687 1.27 1.06 1.57 .00146 22.3 4.69 4.32 -2.60
8CS3.5x059 .773 .940 9.65 2.41 3.20 1.52 .623 1.27 1.05 1.57 .00109 20.2 4.70 4.32 -2.60
8CS2.5x105 .885 1.46 13.6 3.41 3.05 1.19 .669 .903 .715 1.10 .00538 16.7 4.39 3.64 -1.77
8CS2.5x085 .836 1.18 11.1 2.78 3.06 .969 .539 .904 .702 1.10 .00285 13.4 4.42 3.65 -1.76
8CS2.5x070 .800 .976 9.21 2.30 3.07 .800 .442 .905 .692 1.09 .00159 11.0 4.44 3.65 -1.75
8CS2.5x065 .788 .906 8.57 2.14 3.08 .743 .410 .905 .689 1.09 .00128 10.2 4.44 3.65 -1.75
8CS2.5x059 .773 .822 7.79 1.95 3.08 .674 .372 .906 .685 1.09 .000954 9.22 4.45 3.65 -1.75
8CS2x105 .885 1.36 12.0 3.00 2.97 .696 .478 .716 .544 .863 .00499 9.95 4.50 3.35 -1.36
8CS2x085 .836 1.10 9.79 2.45 2.98 .566 .385 .717 .532 .859 .00265 8.01 4.53 3.35 -1.35
8CS2x070 .800 .906 8.11 2.03 2.99 .467 .316 .718 .523 .856 .00148 6.58 4.56 3.36 -1.34
8CS2x065 .788 .841 7.54 1.89 3.00 .435 .294 .719 .520 .855 .00118 6.10 4.57 3.36 -1.34
8CS2x059 .773 .763 6.86 1.72 3.00 .395 .266 .719 .516 .854 .000886 5.53 4.58 3.36 -1.34
7CS4x105 .885 1.67 13.7 3.91 2.86 3.59 1.36 1.46 1.36 1.89 .00615 38.1 4.63 4.53 -3.20
7CS4x085 .836 1.35 11.2 3.19 2.87 2.91 1.09 1.47 1.35 1.88 .00326 30.5 4.64 4.53 -3.19
7CS4x070 .800 1.12 9.24 2.64 2.88 2.39 .898 1.47 1.33 1.88 .00182 24.9 4.64 4.53 -3.18
7CS4x065 .788 1.04 8.60 2.46 2.88 2.22 .833 1.47 1.33 1.87 .00146 23.1 4.65 4.53 -3.17
7CS4x059 .773 .940 7.82 2.23 2.88 2.02 .754 1.46 1.33 1.87 .00109 20.9 4.65 4.53 -3.17
"""

Z_COLUMNS = "A Ix Sx rx Iy Sy ry Ixy Ix2 Iy2 rmin theta J Cw"
Z_SECTIONS = """
12ZS3.25x105 .990 2.09 43.7 7.29 4.57 4.67 1.22 1.49 10.2 2.18 46.2 1.02 76.3 .00769 123
12ZS3.25x085 .960 1.70 35.5 5.92 4.58 3.75 .982 1.49 8.21 1.76 37.5 1.02 76.3 .00408 98.6
12ZS3.25x070 .930 1.40 29.3 4.89 4.58 3.07 .806 1.48 6.74 1.44 31.0 1.02 76.4 .00228 80.8
12ZS2.75x105 .990 1.99 40.0 6.67 4.49 3.13 .938 1.25 7.78 1.55 41.6 .883 78.6 .00731 85.1
12ZS2.75x085 .960 1.61 32.5 5.42 4.49 2.51 .755 1.25 6.28 1.25 33.8 .880 78.6 .00388 68.4
12ZS2.75x070 .930 1.33 26.8 4.47 4.50 2.05 .620 1.24 5.16 1.02 27.9 .878 78.7 .00217 56.0
12ZS2.25x105 .990 1.88 36.3 6.05 4.39 1.96 .692 1.02 5.71 1.03 37.2 .741 80.8 .00692 55.5
12ZS2.25x085 .960 1.53 29.5 4.91 4.40 1.57 .557 1.02 4.61 .831 30.2 .738 80.9 .00367 44.6
12ZS2.25x070 .930 1.26 24.3 4.06 4.40 1.28 .457 1.01 3.78 .681 24.9 .736 80.9 .00205 36.5
10ZS3.25x105 .990 1.88 28.4 5.69 3.89 4.67 1.22 1.58 8.41 2.00 31.1 1.03 72.4 .00692 81.8
10ZS3.25x085 .960 1.53 23.1 4.62 3.89 3.75 .982 1.57 6.79 1.61 25.3 1.03 72.5 .00367 65.9
10ZS3.25x070 .930 1.26 19.1 3.82 3.90 3.07 .806 1.56 5.59 1.32 20.9 1.02 72.6 .00205 54.0
10ZS3.25x065 .920 1.17 17.8 3.55 3.90 2.85 .747 1.56 5.18 1.22 19.4 1.02 72.6 .00164 50.1
10ZS3.25x059 .910 1.06 16.1 3.23 3.91 2.58 .677 1.56 4.70 1.11 17.6 1.02 72.6 .00123 45.3
10ZS2.75x105 .990 1.78 25.9 5.17 3.81 3.13 .938 1.33 6.44 1.43 27.6 .897 75.2 .00654 57.0
10ZS2.75x085 .960 1.44 21.0 4.21 3.82 2.51 .755 1.32 5.20 1.15 22.4 .894 75.4 .00347 45.8
10ZS2.75x070 .930 1.19 17.4 3.47 3.83 2.05 .620 1.32 4.27 .943 18.5 .892 75.4 .00194 37.5
10ZS2.75x065 .920 1.10 16.2 3.23 3.83 1.90 .575 1.31 3.96 .874 17.2 .891 75.5 .00155 34.8
10ZS2.75x059 .910 .999 14.7 2.94 3.83 1.72 .521 1.31 3.59 .792 15.6 .890 75.5 .00116 31.5
10ZS2.25x105 .990 1.67 23.3 4.66 3.73 1.96 .692 1.08 4.72 .962 24.3 .758 78.1 .00615 37.3
10ZS2.25x085 .960 1.36 18.9 3.79 3.74 1.57 .557 1.08 3.81 .773 19.7 .756 78.2 .00326 30.0
10ZS2.25x070 .930 1.12 15.6 3.13 3.75 1.28 .457 1.07 3.13 .633 16.3 .753 78.2 .00182 24.5
10ZS2.25x065 .920 1.04 14.5 2.91 3.75 1.19 .424 1.07 2.90 .587 15.2 .753 78.3 .00146 22.8
10ZS2.25x059 .910 .940 13.2 2.64 3.75 1.08 .384 1.07 2.63 .531 13.8 .752 78.3 .00109 20.6
9ZS2.25x105 .990 1.57 18.1 4.02 3.39 1.96 .692 1.12 4.22 .920 19.1 .766 76.2 .00576 29.7
9ZS2.25x085 .960 1.27 14.7 3.27 3.40 1.57 .557 1.11 3.41 .739 15.5 .763 76.3 .00306 23.8
9ZS2.25x070 .930 1.05 12.2 2.70 3.41 1.28 .457 1.11 2.80 .605 12.8 .761 76.4 .00171 19.5
9ZS2.25x065 .920 .971 11.3 2.51 3.41 1.19 .424 1.11 2.60 .561 11.9 .760 76.4 .00137 18.1
9ZS2.25x059 .910 .881 10.3 2.28 3.41 1.08 .384 1.11 2.36 .508 10.8 .759 76.4 .00102 16.4
8ZS3.25x105 .990 1.67 16.9 4.23 3.18 4.67 1.22 1.67 6.66 1.75 19.8 1.02 66.3 .00615 49.9
8ZS3.25x085 .960 1.36 13.8 3.44 3.19 3.75 .982 1.66 5.38 1.41 16.1 1.02 66.5 .00326 40.1
8ZS3.25x070 .930 1.12 11.4 2.85 3.19 3.07 .806 1.66 4.43 1.15 13.3 1.02 66.6 .00182 32.9
8ZS3.25x065 .920 1.04 10.6 2.65 3.20 2.85 .747 1.66 4.11 1.07 12.4 1.02 66.6 .00146 30.5
8ZS3.25x059 .910 .940 9.62 2.41 3.20 2.58 .677 1.66 3.73 .970 11.2 1.02 66.7 .00109 27.6
8ZS2.75x105 .990 1.57 15.3 3.82 3.12 3.13 .938 1.41 5.09 1.28 17.1 .902 70.0 .00576 34.9
8ZS2.75x085 .960 1.27 12.4 3.11 3.13 2.51 .755 1.41 4.11 1.03 13.9 .899 70.2 .00306 28.0
8ZS2.75x070 .930 1.05 10.3 2.57 3.14 2.05 .620 1.40 3.38 .841 11.5 .897 70.3 .00171 23.0
8ZS2.75x065 .920 .971 9.56 2.39 3.14 1.90 .575 1.40 3.14 .780 10.7 .896 70.3 .00137 21.3
8ZS2.75x059 .910 .881 8.69 2.17 3.14 1.72 .521 1.40 2.85 .706 9.71 .895 70.4 .00102 19.3
8ZS2.25x105 .990 1.46 13.6 3.41 3.05 1.96 .692 1.16 3.73 .872 14.7 .772 73.7 .00538 22.9
8ZS2.25x085 .960 1.19 11.1 2.77 3.06 1.57 .557 1.15 3.01 .700 12.0 .769 73.9 .00285 18.4
8ZS2.25x070 .930 .976 9.18 2.30 3.07 1.28 .457 1.15 2.47 .573 9.89 .767 74.0 .00159 15.1
8ZS2.25x065 .920 .906 8.54 2.13 3.07 1.19 .424 1.15 2.30 .532 9.20 .766 74.0 .00128 14.0
8ZS2.25x059 .910 .822 7.76 1.94 3.07 1.08 .384 1.14 2.08 .481 8.36 .765 74.0 .000954 12.7
7ZS2.25x105 .990 1.36 9.92 2.83 2.70 1.96 .692 1.20 3.23 .815 11.1 .774 70.5 .00499 17.1
7ZS2.25x085 .960 1.10 8.09 2.31 2.71 1.57 .557 1.20 2.61 .655 9.01 .772 70.6 .00265 13.8
7ZS2.25x070 .930 .906 6.70 1.91 2.72 1.28 .457 1.19 2.15 .536 7.45 .769 70.8 .00148 11.3
7ZS2.25x065 .920 .841 6.23 1.78 2.72 1.19 .424 1.19 1.99 .497 6.92 .769 70.8 .00118 10.5
7ZS2.25x059 .910 .763 5.67 1.62 2.72 1.08 .384 1.19 1.81 .450 6.29 .768 70.9 .000886 9.46
6ZS2.25x105 .990 1.25 6.89 2.30 2.35 1.96 .692 1.25 2.73 .745 8.11 .771 66.0 .00461 12.3
6ZS2.25x085 .960 1.02 5.63 1.88 2.36 1.57 .557 1.25 2.21 .599 6.60 .768 66.3 .00244 9.85
6ZS2.25x070 .930 .836 4.66 1.55 2.36 1.28 .457 1.24 1.82 .490 5.46 .766 66.4 .00136 8.07
6ZS2.25x065 .920 .776 4.34 1.45 2.37 1.19 .424 1.24 1.69 .455 5.08 .765 66.5 .00109 7.48
6ZS2.25x059 .910 .704 3.95 1.32 2.37 1.08 .384 1.24 1.53 .412 4.62 .764 66.6 .000817 6.77
4ZS2.25x070 .930 .696 1.82 .910 1.62 1.28 .457 1.36 1.17 .355 2.75 .714 51.5 .00114 3.38
4ZS2.25x065 .920 .646 1.70 .848 1.62 1.19 .424 1.36 1.09 .329 2.56 .714 51.6 .000910 3.14
4ZS2.25x059 .910 .586 1.55 .773 1.62 1.08 .384 1.36 .986 .298 2.32 .713 51.7 .000680 2.84
3.5ZS1.5x070 .680 .521 .985 .563 1.38 .396 .208 .872 .472 .134 1.25 .508 61.0 .000850 .830
3.5ZS1.5x065 .670 .483 .919 .525 1.38 .367 .193 .871 .438 .125 1.16 .508 61.1 .000681 .769
3.5ZS1.5x059 .660 .439 .838 .479 1.38 .331 .175 .868 .398 .113 1.06 .507 61.2 .000509 .695
"""

Dimensions = tuple[float, float, float, float]      # H, B, D, t
Table = list[tuple[str, Dimensions, dict[str, float]]]

# column -> (magnitude, unit, formulation)
COLUMNS = {
    "A": ("A", "in²", F_LINEAR), "Ix": ("Ix", "in⁴", F_LINEAR), "Sx": ("Sx", "in³", F_LINEAR), "rx": ("rx", "in", F_LINEAR),
    "Iy": ("Iy", "in⁴", F_LINEAR), "Sy": ("Sy (labios)", "in³", F_LINEAR), "ry": ("ry", "in", F_LINEAR),
    "x": ("x̄ (desde la cara del alma)", "in", F_LINEAR), "m": ("m (centro de cortante a la línea media del alma)", "in", F_CORNERS),
    "J": ("J", "in⁴", F_LINEAR), "Cw": ("Cw", "in⁶", F_CORNERS), "j": ("j (Ec. 2.3.1-6)", "in", F_J), "ro": ("ro", "in", F_CORNERS),
    "xo": ("xo", "in", F_CORNERS), "Ixy": ("Ixy", "in⁴", F_LINEAR), "Ix2": ("Ix2 (menor)", "in⁴", F_LINEAR),
    "Iy2": ("Iy2 (mayor)", "in⁴", F_LINEAR), "rmin": ("r mínimo", "in", F_LINEAR), "theta": ("θ (de x al eje menor)", "°", F_LINEAR),
}


def _table(text: str, columns: str) -> Table:
    table: Table = []
    for line in text.strip().splitlines():
        name, lip, *values = line.split()
        h, b, t = (float(v) for v in re.split("[CZ]S|x", name))
        book = {k: float(v) for k, v in zip(columns.split(), values, strict=True)}
        table.append((name.replace("x", "×"), (h, b, float(lip), t / 1000), book))
    return table


@cache
def _section(shape: str, dimensions: Dimensions, r: float = R) -> SectionProperties:
    return report.section(shape, *dimensions, r, 90.0 if shape == "C_LIPPED" else 50.0)


def _repo(shape: str, dimensions: Dimensions) -> dict[str, float]:
    p, t = _section(shape, dimensions).properties, dimensions[3]
    values = {"A": p["A"] / IN2, "Sx": p["Sx"] / IN3, "Sy": p["Sy"] / IN3, "rx": p["rx"] / IN, "ry": p["ry"] / IN, "Cw": p["Cw"] / IN6,
              **{k: p[k] / IN4 for k in ("Ix", "Iy", "J")}}
    if shape == "C_LIPPED":
        return values | {"x": p["xcent"] / IN, "xo": p["xo"] / IN, "m": (-p["xo"] - p["xcent"]) / IN + t / 2, "j": p["j_asym"] / IN,
                         "ro": p["ro"] / IN}
    return values | {"Ixy": p["Ixy"] / IN4, "Ix2": p["I2"] / IN4, "Iy2": p["I1"] / IN4, "rmin": math.sqrt(p["I2"] / p["A"]) / IN,
                     "theta": 90 + p["theta_p_deg"]}


def _cw_sharp(shape: str, dimensions: Dimensions) -> float:
    """Cw of the repo with R = 0, the midline of the Manual's formulas (pp. I-50 and I-55)."""
    return _section(shape, dimensions, 0.0).properties["Cw"] / IN6


def _xo_manual(d: Dimensions) -> float:
    """xo = -(xc + m), p. I-49: xc of the rounded section and m of the sharp midline."""
    sharp = _section("C_LIPPED", d, 0.0).properties
    return -(_section("C_LIPPED", d).properties["xcent"] - sharp["xo"] - sharp["xcent"]) / IN


def j_manual(d: Dimensions) -> float:
    """j of p. I-50: βw, βf and βl on the sharp midline, about the centroid of the rounded section and with its Iy."""
    h, b, lip, t = d
    p = _section("C_LIPPED", d).properties
    a, b, c, xc = h - t, b - t, lip - t / 2, p["xcent"] / IN - t / 2
    e = b - xc
    beta_w = -(t * xc * a**3 / 12 + t * xc**3 * a)
    beta_f = t / 2 * (e**4 - xc**4) + t * a**2 / 4 * (e**2 - xc**2)
    beta_l = 2 * c * t * e**3 + 2 / 3 * t * e * ((a / 2)**3 - (a / 2 - c)**3)
    return (beta_w + beta_f + beta_l) / (2 * p["Iy"] / IN4) - _xo_manual(d)


def _worst(table: Table, column: str, compute: Callable[[Dimensions], float]) -> str:
    """Largest difference with the table, in %, of a magnitude recomputed with the Manual's own formulation."""
    return report.comma(100 * max(abs(compute(d) / book[column] - 1) for _, d, book in table), 2) + " %"


def _rows(shape: str, table: Table, columns: str) -> tuple[list[Row], dict[str, str]]:
    """One row per property, the section with the largest difference, and the mean difference of each property."""
    rows: list[Row] = []
    means: dict[str, str] = {}
    for column in columns.split():
        label, unit, formulation = COLUMNS[column]
        results = [(_repo(shape, d)[column] / book[column] - 1, name, book[column], _repo(shape, d)[column]) for name, d, book in table]
        _, name, book_value, repo = max(results, key=lambda r: abs(r[0]))
        rows.append((f"{label}, {name}", book_value, repo, unit, formulation))
        means[column] = f"{100 * sum(r[0] for r in results) / len(results):+.2f}".replace(".", ",") + " %"
    return rows, means


def table_i_1() -> Example:
    table = _table(C_SECTIONS, C_COLUMNS)
    rows, mean = _rows("C_LIPPED", table, C_COLUMNS)
    return ("Tabla I-1, propiedades brutas de C con labio (pp. I-19 y I-20)", f"{len(table)} perfiles; cada fila es el de mayor "
            f"diferencia. Diferencia media: Cw {mean['Cw']}, j {mean['j']}, m {mean['m']}, xo {mean['xo']}, ro {mean['ro']}; las demás, "
            f"entre {mean['A']} (A) y {mean['Iy']} (Iy). **Causa comprobada:** el Manual calcula m y Cw con esquinas rectas (pp. I-49 y "
            f"I-50); el repo con R = 0 reproduce su Cw con diferencia máxima de {_worst(table, 'Cw', lambda d: _cw_sharp('C_LIPPED', d))}. "
            "Su j integra β con esquinas rectas, pero respecto al centroide de la sección redondeada y dividido por el Iy de esta; con esa "
            f"fórmula se reproduce su j con {_worst(table, 'j', j_manual)}, y su xo con {_worst(table, 'xo', _xo_manual)}. El repo usa "
            "esquinas redondeadas en todas las propiedades (D1). La página I-21, con 7CS2.5, 6CS y 4CS, falta en el PDF.", rows)


def table_i_4() -> Example:
    table = _table(Z_SECTIONS, Z_COLUMNS)
    rows, mean = _rows("Z_LIPPED", table, Z_COLUMNS)
    others = [v for k, v in mean.items() if k != "Cw"]
    low, high = (f(others, key=lambda v: float(v[:-2].replace(",", "."))) for f in (min, max))
    return ("Tabla I-4, propiedades brutas de Z con labio a 50° (pp. I-32 a I-34)", f"{len(table)} perfiles; cada fila es el de mayor "
            f"diferencia. Diferencia media: Cw {mean['Cw']}; las demás, entre {low} y {high}. **Causa comprobada de Cw:** el Manual usa "
            "esquinas rectas (p. I-55); el repo con R = 0 lo reproduce con diferencia máxima de "
            f"{_worst(table, 'Cw', lambda d: _cw_sharp('Z_LIPPED', d))}. **Hipótesis del resto:** el labio impreso está redondeado a "
            "0,01 in; se agrupa por espesor y es mayor en t = 0,085 in (labio impreso 0,960 in). La convención de medidas de la figura "
            "3.3.4-1 (p. I-53) es la del repo: B y el labio se miden hasta el vértice exterior.", rows)

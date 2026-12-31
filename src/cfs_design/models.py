"""Input (MemberInput, CaseDemand) and result (DesignResult) models. Units: mm, MPa, kN, kN·m, kN·m² (bimoment).

Input policy: unknown keys are rejected; a section is given by catalog name or by geometry,
never by loose properties; a material is a catalog name, never loose Fy/Fu numbers; the loads come
only from the ETABS workbooks named in `etabs` (ET-1), never typed as cases.
Shape-specific required dimensions are checked by sections/.
"""
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Method = Literal["DSM", "EWM", "both"]
BucklingSource = Literal["analytical", "fsm"]
HoleShape = Literal["circular", "slotted", "rectangular"]
ShapeKind = Literal["C_LIPPED", "C_UNLIPPED", "Z_LIPPED", "HAT", "ANGLE", "ANGLE_LIPPED", "SIGMA"]


class Status(str, Enum):
    """PASS / FAIL with a capacity; INCOMPLETE (missing data or rule); NOT_APPLICABLE; OUT_OF_METHOD_SCOPE (D12-D14)."""

    PASS = "PASS"
    FAIL = "FAIL"
    INCOMPLETE = "INCOMPLETE"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    OUT_OF_METHOD_SCOPE = "OUT_OF_METHOD_SCOPE"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SectionInput(_Strict):
    """Catalog `name`, or `shape` with out-to-out dimensions (DC-3): H depth, B flange, D lip, t design thickness,
    R inside bend radius, lip_angle between lip and flange in degrees (D3: required for Z_LIPPED, 90 for C_LIPPED)."""

    name: str | None = None
    shape: ShapeKind | None = None
    H: float | None = Field(default=None, gt=0)
    B: float | None = Field(default=None, gt=0)
    D: float | None = Field(default=None, gt=0)
    t: float | None = Field(default=None, gt=0)
    R: float | None = Field(default=None, ge=0)
    lip_angle: float | None = Field(default=None, gt=0, le=90)

    @model_validator(mode="after")
    def _name_xor_shape(self) -> "SectionInput":
        if (self.name is None) == (self.shape is None):
            raise ValueError("section needs exactly one of `name` (catalog) or `shape` (geometry)")
        if self.name is not None and any(v is not None for v in (self.H, self.B, self.D, self.t, self.R, self.lip_angle)):
            raise ValueError("a catalog section takes no dimensions")
        if self.shape is not None and self.t is None:
            raise ValueError("a geometric section needs the thickness `t`")
        return self


class Lengths(_Strict):
    """Unbraced lengths (mm) about x, y and for twisting."""

    Lx: float | None = Field(default=None, gt=0)
    Ly: float | None = Field(default=None, gt=0)
    Lz: float | None = Field(default=None, gt=0)


class Factors(_Strict):
    Kx: float = Field(default=1.0, gt=0)
    Ky: float = Field(default=1.0, gt=0)
    Kt: float = Field(default=1.0, gt=0)


class BucklingInput(_Strict):
    """Origin of the elastic critical loads (DC-2): `fsm` takes local and distortional buckling from finite strips (extra [fsm]).

    local_half_wavelength, distortional_half_wavelength: with `fsm`, half-wavelengths (mm) used only where the signature curve has
        no minimum of that mode (M8-3); a declared length never replaces a minimum.
    Lm: distance between discrete restraints that restrict distortional buckling (mm), compression and flexure.
    k_phi: continuous rotational stiffness at the flange/web juncture (N·mm/mm/rad); S100-24 2.3.3 permits zero (D7).
        If k_phi > 0, 2.3.3 sets Lm = Lcrd and a declared Lm is not used (A2-1).
    """

    source: BucklingSource = "analytical"
    local_half_wavelength: float | None = Field(default=None, gt=0)
    distortional_half_wavelength: float | None = Field(default=None, gt=0)
    Lm: float | None = Field(default=None, gt=0)
    k_phi: float | None = Field(default=None, ge=0)


class FlexureInput(_Strict):
    """Cb: moment gradient factor for Mcre (required, no default).

    twisting_prevented: the member is loaded in a plane through the shear center or restrained against
    twisting, the condition of Chapter F (p. 48; D-F1). Missing -> INCOMPLETE; false -> the cases
    need their bimoments (etabs.bimoments) and Section H4 (M8-15).
    The inelastic reserve is part of the 2024 DSM equations (F2.2, F3.2, F4) and has no switch (D-F3).
    """

    Cb: float | None = Field(default=None, gt=0)
    twisting_prevented: bool | None = None


class HolesInput(_Strict):
    """Web holes of the member (M9-2): one line of equal, flat-punched holes centred at mid-depth of the web, without edge stiffeners.
    Without this block the member has no holes. Dimensions as in Commentary Figure C-G3-1 (mm).

    dh: depth of the hole; Lh: its length along the member (a circular hole takes only dh). corner_radius: of a rectangular or square
        hole; a slotted one has dh/2.
    s: centre-to-centre spacing; single: there is only one hole. One of the two is required.
    end_distance: from the end of the member to the nearest edge of the first hole, at the end where it is smaller.
    """

    shape: HoleShape
    dh: float = Field(gt=0)
    Lh: float | None = Field(default=None, gt=0)
    corner_radius: float | None = Field(default=None, ge=0)
    s: float | None = Field(default=None, gt=0)
    single: bool = False
    end_distance: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _consistent(self) -> "HolesInput":
        if self.shape == "circular":
            if self.Lh not in (None, self.dh):
                raise ValueError("a circular hole takes only its diameter dh")
        elif self.Lh is None:
            raise ValueError("a slotted or rectangular hole needs its length Lh")
        if self.shape == "slotted" and self.length < self.dh:
            raise ValueError("a slotted hole runs along the member: Lh must not be smaller than dh")
        if self.shape != "rectangular" and self.corner_radius is not None:
            raise ValueError("corner_radius is only for rectangular holes")
        if self.single == (self.s is not None):
            raise ValueError("holes need exactly one of `s` (spacing) or `single: true`")
        if self.s is not None and self.s <= self.length:
            raise ValueError("the spacing s of the holes must be larger than their length Lh")
        return self

    @property
    def length(self) -> float:
        return self.dh if self.Lh is None else self.Lh


class TorsionInput(_Strict):
    """shear_checked: the shear stresses of the torsion were checked separately, by tests or rational analysis: G8.2 is reserved
    (p. 68; A1.2.6, p. 2). Anything but true leaves the torsion check INCOMPLETE (M8-16)."""

    shear_checked: bool | None = None


class TensionInput(_Strict):
    """Anet_Ag: net area over gross area for D3 (p. 42), 1.0 without holes. Missing -> INCOMPLETE (M5-3). It also covers the bolt
    holes of the connections; D3 takes the smaller of this area and the one that `holes` leaves (M9-7)."""

    Anet_Ag: float | None = Field(default=None, gt=0, le=1)


class WebCripplingInput(_Strict):
    """A point where a concentrated load or reaction bears on the flange (M5-1); its Pw is read from ETABS.

    x: ETABS station (mm). N: bearing length (mm). load_case: end or interior, one-flange or two-flange loading (G5, p. 61).
    fastened: flange fastened to the support. end_distance: from the edge of the bearing to the end of the member (mm); it
    checks end against interior and is the overhang Lo of Eq. G5-3. hole_distance: from the edge of the bearing to the nearest web
    hole (mm), required if the member has `holes`; negative if a hole reaches within the bearing length (G6, p. 65).
    """

    x: float = Field(ge=0)
    N: float = Field(gt=0)
    load_case: Literal["EOF", "IOF", "ETF", "ITF"]
    fastened: bool
    end_distance: float = Field(ge=0)
    hole_distance: float | None = None


class BearingDemand(_Strict):
    """Pw (kN) of a case at a declared bearing point and how it was read from V2; None when it cannot be read (M5-1)."""

    point: WebCripplingInput
    Pw: float | None
    source: str


class SegmentCb(_Strict):
    """Cb of Eq. 2.3.1-8 (p. 2-4) for the unbraced segment that holds a station, from the ETABS moment diagram (ET-3)."""

    Cb: float
    Mmax: float
    MA: float
    MB: float
    MC: float
    segment_start_m: float
    segment_end_m: float
    unbraced_length_m: float


class CaseDemand(_Strict):
    """One LRFD load case: one row (station, combination, step) of the ETABS tables (ET-1), never typed by the user.

    Pu > 0 compression, < 0 tension (kN); M in kN·m; V in kN; Bu in kN·m². Muy > 0 puts the lip tips of a C in
    compression, Muy < 0 its web (D-F2); the sign of Mux does not matter. Cb_x and Cb_y: Cb of the segment of the
    station for bending about x and y (ET-3); None when the template declares flexure.Cb or Cb cannot be computed.
    Bu: bimoment of the row in the table etabs.bimoments; None when it has none (M8-7).
    bearing: the declared bearing point at the station, if any (M5-1). element, combination (with its Max or Min) and
    station_m identify the ETABS row; they do not enter the calculation.
    """

    name: str
    element: str | None = None
    combination: str | None = None
    station_m: float | None = None
    Pu: float = 0.0
    Mux: float = 0.0
    Muy: float = 0.0
    Vux: float = 0.0
    Vuy: float = 0.0
    Bu: float | None = None
    Cb_x: SegmentCb | None = None
    Cb_y: SegmentCb | None = None
    bearing: BearingDemand | None = None


class EtabsInput(_Strict):
    """Where the loads of the member come from (ET-1): the Element Forces table and the combinations workbook that ETABS
    exports, as paths relative to the template, and the Unique Names of the elements that make up the member.

    positive_M2_compresses: which side of a C a positive ETABS M2 compresses, `lips` or `web` (ET-2); ETABS does not
    export the orientation of the section. Required for a C with M2 ≠ 0; otherwise its flexure_y check is INCOMPLETE.
    analysis: what the ETABS analysis includes, `second_order` (P-Δ and P-δ) or `p_delta` (only P-Δ: moments with
    compression are amplified by B1). Required where compression acts with bending; otherwise H1 is INCOMPLETE (M6-1).
    bimoments: workbook with the bimoment of each element, combination, step and station, for a member that can twist (M8-7).
    """

    forces: str
    combinations: str
    unique_names: list[str] = Field(min_length=1)
    positive_M2_compresses: Literal["lips", "web"] | None = None
    analysis: Literal["second_order", "p_delta"] | None = None
    bimoments: str | None = None

    @model_validator(mode="after")
    def _unique(self) -> "EtabsInput":
        if len(set(self.unique_names)) != len(self.unique_names):
            raise ValueError("etabs.unique_names must not repeat")
        return self


class MemberInput(_Strict):
    """One template per member: the member data and the `etabs` block its load cases come from (ET-1).

    web_crippling: every point where a load or reaction bears on the flange. None (not declared) leaves the cases with
    shear in the web INCOMPLETE; [] states that nothing bears on the unstiffened web (M5-2).

    The public input (execution.execute_template, CLI) requires `etabs`; the engine itself takes the member and its
    cases, so that internal callers (tests, the contrast report) can run it without workbooks.
    """

    section: SectionInput
    material: str
    lengths: Lengths = Lengths()
    factors: Factors = Factors()
    method: Method = "DSM"
    buckling: BucklingInput = BucklingInput()
    flexure: FlexureInput | None = None
    tension: TensionInput | None = None
    torsion: TorsionInput | None = None
    web_crippling: list[WebCripplingInput] | None = None
    holes: HolesInput | None = None
    etabs: EtabsInput | None = None

    @model_validator(mode="after")
    def _unique_bearing_points(self) -> "MemberInput":
        stations = [p.x for p in self.web_crippling or []]
        if len(set(stations)) != len(stations):
            raise ValueError("web_crippling must not repeat a station x")
        if self.holes is None and any(p.hole_distance is not None for p in self.web_crippling or []):
            raise ValueError("web_crippling.hole_distance needs the block `holes`")
        return self

    @model_validator(mode="after")
    def _bimoments_only_if_it_can_twist(self) -> "MemberInput":
        prevented = self.flexure is not None and self.flexure.twisting_prevented is True
        if self.etabs is not None and self.etabs.bimoments is not None and prevented:
            raise ValueError("etabs.bimoments contradicts flexure.twisting_prevented: true; a member with bimoments can twist (M8-15)")
        return self

    @property
    def can_twist(self) -> bool:
        """The template states that the member is not restrained against twisting: torsion is checked in every case (M8-15)."""
        return self.flexure is not None and self.flexure.twisting_prevented is False


class Check(BaseModel):
    """One check per demand or interaction. capacity is φRn when computed; in an interaction, demand is the left-hand side of
    the governing equation of Chapter H and capacity its limit."""

    model_config = ConfigDict(frozen=True)

    check: str
    chapter: str
    demand: float
    status: Status
    capacity: float | None = None
    ratio: float | None = None
    method: str | None = None
    result: dict[str, Any] = Field(default_factory=dict)
    errors: list[dict[str, Any]] = Field(default_factory=list)


class CaseResult(BaseModel):
    """`forces`: the ETABS row as it came (Pu, Mux, Muy, Vux, Vuy), before any B1 amplification, and its Bu
    (None when the case has no bimoment)."""

    model_config = ConfigDict(frozen=True)

    name: str
    element: str | None = None
    combination: str | None = None
    station_m: float | None = None
    forces: dict[str, float | None] = Field(default_factory=dict)
    status: Status
    ratio: float | None
    checks: list[Check]


class DesignResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: Status
    ratio: float | None
    governing: str | None
    material: dict[str, Any]
    section: dict[str, Any] | None = None
    buckling: dict[str, Any] | None = None
    etabs: dict[str, Any] | None = None
    cases: list[CaseResult]
    errors: list[dict[str, Any]] = Field(default_factory=list)

"""AISI S100-24 Chapter F, Members in Flexure (pp. 48-55), LRFD. Units: any consistent set (N·mm, MPa, mm³).

Transcribed from the 2024 edition: the Direct Strength Method includes the inelastic reserve through
Mp (Eq. F2.2-1), ks, αs, βs and the strain limit My3 (Eqs. F3.2-1, F4-1); earlier editions differ.
Not here: F2.1.1 and F3.1.1 (inelastic reserve of the EWM, optional; M7-2), F2.3 and F3.3 (cylindrical tubes), and the
cap Mne ≤ My of F2.2 (p. 51) that applies only when the cold work of forming is included in Fy (disabled, DC-6).
In a member with holes Mne, My, Mp, ks and βs are still those of the gross section.
"""
import math

PHI_B = 0.90
"""F2, F3, F4 (pp. 48, 51, 54): resistance factor φb, LRFD."""

LAMBDA_DSM_MAX = 5.0
"""F3.2 (p. 52) and F4 (p. 54): DSM equations apply for λℓ ≤ 5 and λd ≤ 5."""

FCRE_FY_YIELDING, FCRE_FY_ELASTIC = 2.78, 0.56
"""F2.1, p. 49: limits of Fcre/Fy between the stresses of Eqs. F2.1-3, F2.1-4 and F2.1-5."""

BETA_S_MIN = 0.4
"""Eqs. F3.2-4 (p. 52) and F4-3 (p. 55): βs = 2yc/d ≥ 0.4."""


def my(sf: float, fy: float) -> float:
    """Eq. F2.1-2, p. 48: My = Sf Fy, Sf the full section modulus at the extreme fiber in first yielding."""
    return sf * fy


def fn_ewm(fy: float, fcre: float) -> float:
    """F2.1, p. 49: Fn = Fy for Fcre ≥ 2.78Fy (Eq. F2.1-3, p. 49); Fn = (10/9)Fy[1 − 10Fy/(36Fcre)] for 2.78Fy > Fcre > 0.56Fy
    (Eq. F2.1-4, p. 49); Fn = Fcre for Fcre ≤ 0.56Fy (Eq. F2.1-5, p. 49)."""
    if fcre >= FCRE_FY_YIELDING * fy:
        return fy
    if fcre > FCRE_FY_ELASTIC * fy:
        return 10 / 9 * fy * (1 - 10 * fy / (36 * fcre))
    return fcre


def mne_ewm(sfc: float, fn: float, m_y: float) -> float:
    """Eq. F2.1-1, p. 48: Mne = Sfc Fn ≤ My, Sfc the full section modulus at the extreme compression fiber."""
    return min(sfc * fn, m_y)


def mnl_ewm(sec: float, fn: float, set_: float, fy: float) -> float:
    """Eq. F3.1-1, p. 51: Mnℓ = Sec Fn ≤ Set Fy, moduli of the effective section at the extreme compression and tension fibers."""
    return min(sec * fn, set_ * fy)


def mp(zf: float, fy: float) -> float:
    """Eq. F2.2-3, p. 50: Mp = Zf Fy."""
    return zf * fy


def mne_dsm(m_p: float, m_cre: float) -> float:
    """Eqs. F2.2-1 and F2.2-2, p. 50: Mne = Mp (1 − 0.25 Mp/Mcre) for Mcre > 0.5 Mp; Mne = Mcre otherwise."""
    if m_cre > 0.5 * m_p:
        return m_p * (1 - 0.25 * m_p / m_cre)
    return m_cre


def mne_bar(m_ne: float, m_y: float) -> float:
    """F3.2, p. 52: M̄ne = lesser of Mne and My."""
    return min(m_ne, m_y)


def ks(m_p: float, m_y: float) -> float:
    """Eq. F3.2-3, p. 52: ks = Mp/My."""
    return m_p / m_y


def beta_s(yc: float, d: float) -> float:
    """Eqs. F3.2-4 (p. 52) and F4-3 (p. 55): βs = 2yc/d ≥ 0.4."""
    return max(2 * yc / d, BETA_S_MIN)


def my3(m_p: float, m_y: float) -> float:
    """Eq. F3.2-5, p. 52: My3 = Mp − (Mp − My)/9, member moment at the strain limit."""
    return m_p - (m_p - m_y) / 9


def lambda_local(m_ne_bar: float, m_crl: float) -> float:
    """Eq. F3.2-2, p. 52: λℓ = √(M̄ne/Mcrℓ)."""
    return math.sqrt(m_ne_bar / m_crl)


def mnl_dsm(k_s: float, m_ne_bar: float, alpha_s: float, b_s: float, lam_l: float, m_y3: float) -> float:
    """Eq. F3.2-1, p. 52: Mnℓ = ks M̄ne (1 + 0.10 αs λℓ²)/(1 + 0.55 βs λℓ²) ≤ My3, for λℓ ≤ 5."""
    return min(k_s * m_ne_bar * (1 + 0.10 * alpha_s * lam_l**2) / (1 + 0.55 * b_s * lam_l**2), m_y3)


def mpnet(zfnet: float, fy: float) -> float:
    """Eq. F3.2-7, p. 53: Mpnet = Zfnet Fy."""
    return zfnet * fy


def my3net(m_pnet: float, m_ynet: float) -> float:
    """Eq. F3.2-8, p. 53: My3net = Mpnet − (Mpnet − Mynet)/9."""
    return m_pnet - (m_pnet - m_ynet) / 9


def mynet(sfnet: float, fy: float) -> float:
    """Eq. F3.2-9, p. 53: Mynet = Sfnet Fy, Sfnet the net section modulus at the extreme fiber in first yielding."""
    return sfnet * fy


def mnl_dsm_net(m_pnet: float, ks_mne: float, alpha_s: float, b_s: float, lam_l: float, m_y3net: float) -> float:
    """Eq. F3.2-6, p. 53, members with holes: Mnℓ = Mpnet (1 + 0.10 αs λℓ²)/[1 + 0.55 βs λℓ² (Mpnet/(ks M̄ne))] ≤ My3net, with λℓ from the
    Mcrℓ of the net section; ks_mne = ks M̄ne. Mnℓ is the lesser of this and Eq. F3.2-1 with the lesser Mcrℓ of the gross and net
    sections."""
    return min(m_pnet * (1 + 0.10 * alpha_s * lam_l**2) / (1 + 0.55 * b_s * lam_l**2 * (m_pnet / ks_mne)), m_y3net)


def lambda_distortional(m_y: float, m_crd: float) -> float:
    """Eq. F4-2, p. 54: λd = √(My/Mcrd)."""
    return math.sqrt(m_y / m_crd)


def mnd_dsm(m_p: float, alpha_s: float, b_s: float, lam_d: float, m_y3: float) -> float:
    """Eq. F4-1, p. 54: Mnd = Mp (1 + 0.07 αs λd²)/(1 + 0.60 βs λd²) ≤ My3, for λd ≤ 5."""
    return min(m_p * (1 + 0.07 * alpha_s * lam_d**2) / (1 + 0.60 * b_s * lam_d**2), m_y3)


def mnd_dsm_net(m_pnet: float, m_p: float, alpha_s: float, b_s: float, lam_d: float, m_y3net: float) -> float:
    """Eq. F4-4, p. 55, members with holes: Mnd = Mpnet (1 + 0.07 αs λd²)/[1 + 0.60 βs λd² (Mpnet/Mp)] ≤ My3net."""
    return min(m_pnet * (1 + 0.07 * alpha_s * lam_d**2) / (1 + 0.60 * b_s * lam_d**2 * (m_pnet / m_p)), m_y3net)

"""Appendix A-15: recharge and seasonal soil water storage (MATLAB: Method_A15.m).

Daily soil water balance with Van Genuchten-Mualem unsaturated conductivity.
"""
import numpy as np

VAN_GENUCHTEN_N = 1.56


def method_a15(P, ET, CS, Q, Smax, FC, PWP, Ks):
    """Run the daily soil water balance.

    Params:
        P, ET, CS, Q -- Daily series (mm): precipitation, evapotranspiration,
                        canopy storage and runoff. Same length.
        Smax         -- Maximum soil water content (mm).
        FC           -- Field capacity (mm). Also the initial water content.
        PWP          -- Permanent wilting point (mm).
        Ks           -- Saturated hydraulic conductivity (mm/d).

    Returns:
        (R, Sw, Rr) -- Recharge (mm), soil water content (mm) and potential
                       recharge by conductivity (mm).
    """
    P, ET, CS, Q = (np.asarray(v, dtype=float).ravel() for v in (P, ET, CS, Q))
    if not P.size == ET.size == CS.size == Q.size:
        raise ValueError("P, ET, CS and Q must have the same length")

    n = VAN_GENUCHTEN_N
    m = 1 - (1 / n)
    R = np.zeros(P.size)
    Sw = np.zeros(P.size)
    Rr = np.zeros(P.size)
    Swo = FC

    for i in range(P.size):
        infil = P[i] - ET[i] - CS[i] - Q[i]
        Swi = Swo + infil
        if Swi < 0:
            Swi = 0.0
        if infil < 0:
            infil = 0.0

        if Swi >= Smax:
            R[i] = infil
            Swi = Smax
        elif FC < Swi < Smax:
            Se = (Swi - PWP) / (Smax - PWP)
            if Se < 0:
                raise ValueError("Invalid soil parameters: field capacity is below the wilting point")
            Ksi = Ks * (Se ** 0.5) * (1 - (1 - Se ** (1 / m)) ** m) ** 2
            Rr[i] = (infil / (Smax - FC)) * Ksi
            R[i] = np.fmin(Rr[i], infil)    # like MATLAB min(), ignores NaN
            Swi = Swi - R[i]

        Sw[i] = Swi
        Swo = Swi

    return R, Sw, Rr

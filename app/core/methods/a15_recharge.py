"""Appendix A-15: recharge and seasonal soil water storage (MATLAB: Method_A15.m).

Daily soil water balance with Van Genuchten-Mualem unsaturated conductivity.

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Estimates the seasonal water availability for a basin as described in
# Appendix A-15: Increased recharge and seasonal water availability method.
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#    P    [mm]   : Precipitation time series
#    ET   [mm]   : Potential evapotranspiration time series
#    CS   [mm]   : Canopy storage time series
#    Q    [mm]   : Runoff time series
#    Smax [mm]   : Soil water content at saturation
#    FC   [mm]   : Soil water content at field capacity
#    PWP  [mm]   : Soil water content at permanent wilting point
#    Ks   [mm/d] : Saturation hydraulic conductivity
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#    R    [mm]   : Recharge time series
#    Sw   [mm]   : Soil water content time series
#    Rr   [mm]   : Percolation time series
#
# -------------------------------------------------------------------------
#                               REFERENCES
# -------------------------------------------------------------------------
#    Fan, Y., Gong, J., Wang, Y., Shao, X., & Zhao, T. (2019). Application
#    of Philip infiltration model to film hole irrigation. Water Supply,
#    19(3), 978-985. https://doi.org/10.2166/ws.2018.185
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

    # Van Genuchten-Mualem parameters [Dimensionless]. The loam soil
    # parameterization reported by Fan et al. (2018) is used (n = 1.56).
    n = VAN_GENUCHTEN_N
    m = 1 - (1 / n)
    # Recharge [mm]
    R = np.zeros(P.size)
    # Soil water content [mm]
    Sw = np.zeros(P.size)
    # Percolation from the soil to the aquifer [mm]
    Rr = np.zeros(P.size)
    # Soil water content init [mm]: the soil starts at field capacity
    Swo = FC

    for i in range(P.size):
        # Infiltration [mm]
        infil = P[i] - ET[i] - CS[i] - Q[i]

        # Soil water content change [mm]
        Swi = Swo + infil

        # Check soil moisture: it cannot be negative
        if Swi < 0:
            Swi = 0.0

        # Check infiltration: a negative balance does not leave the soil
        # (it was already discounted from the soil water above)
        if infil < 0:
            infil = 0.0

        # Balance
        if Swi >= Smax:
            # Saturated soil: all the infiltration is recharge
            # Recharge [mm]
            R[i] = infil
            # Soil moisture [mm]
            Swi = Smax
        elif FC < Swi < Smax:
            # To estimate how much water percolates from the soil to the
            # aquifer, Darcy's law is used: q = Ki*i, where i is the hydraulic
            # gradient and Ki is the hydraulic conductivity for the moisture
            # at time i. To estimate i, it is assumed to be proportional to
            # the ratio between the infiltrated water in the soil and the
            # saturation water content of the soil. Ki is estimated with the
            # van Genuchten-Mualem model, with the parameterization of a loam
            # soil according to the parameters reported by Fan et al. (2018).

            # Saturation percentage [Dimensionless]
            Se = (Swi - PWP) / (Smax - PWP)
            # PWP > FC makes Se negative and the power below NaN: stop with a
            # clear message (MATLAB would silently return complex numbers)
            if Se < 0:
                raise ValueError("Invalid soil parameters: field capacity is below the wilting point")
            # Hydraulic conductivity for soil moisture content i [mm/d]
            Ksi = Ks * (Se ** 0.5) * (1 - (1 - Se ** (1 / m)) ** m) ** 2
            # Percolated water [mm]
            Rr[i] = (infil / (Smax - FC)) * Ksi
            # Recharge [mm]: it cannot exceed the infiltration. fmin works
            # like MATLAB min(): it ignores NaN
            R[i] = np.fmin(Rr[i], infil)
            # Soil moisture [mm]
            Swi = Swi - R[i]
        # else: Swi <= FC, the soil retains the water and Recharge [mm] = 0

        # Soil water content [mm]
        Sw[i] = Swi
        Swo = Swi

    return R, Sw, Rr

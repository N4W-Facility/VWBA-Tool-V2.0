"""Standardized Precipitation Index (MATLAB: Index_SPI.m).

One approved correction with respect to MATLAB: the monthly totals (see
monthly_totals). For each calendar period the best of 12 distributions (lowest RMSE against the
empirical CDF) is fitted by maximum likelihood, as MATLAB fitdist() does.
"""
from typing import NamedTuple

import numpy as np
from scipy import optimize, special, stats

from .timeseries import date_parts


class SPIResult(NamedTuple):
    dates: np.ndarray            # first day of each period, datetime64[D]
    spi: np.ndarray
    drought_class: np.ndarray    # 1 wet, 2 mild, 3 moderate, 4 severe, 5 extreme
    distributions: list[str]     # distribution chosen for each calendar period


# --------------------------------------------------------------------------
# Distribution fits: each returns the CDF as a function
# --------------------------------------------------------------------------

def _minimize(nll, start):
    """Nelder-Mead with restarts, accurate enough to match MATLAB."""
    best = np.asarray(start, dtype=float)
    value = nll(best)
    for _ in range(6):
        res = optimize.minimize(nll, best, method="Nelder-Mead",
                                options={"xatol": 1e-10, "fatol": 1e-12,
                                         "maxiter": 20000, "maxfev": 20000})
        improved = res.fun < value - 1e-11
        if res.fun <= value:
            best, value = res.x, res.fun
        if not improved:
            break
    if not np.isfinite(value):
        raise ValueError("Distribution fit did not converge")
    return best


def _fminsearch(nll, start, tol=1e-6, max_iter=200, max_evals=400):
    """One Nelder-Mead run with MATLAB fminsearch() simplex and stop settings.

    Used where MATLAB stops before a true optimum (small samples), so the same
    algorithm, start values and tolerances are needed to get the same result.
    """
    res = optimize.minimize(nll, np.asarray(start, dtype=float), method="Nelder-Mead",
                            options={"xatol": tol, "fatol": tol,
                                     "maxiter": max_iter, "maxfev": max_evals})
    return res.x


def _solve_shape(x):
    """Shape a of a gamma MLE: log(a) - psi(a) = log(mean(x)) - mean(log(x))."""
    s = np.log(x.mean()) - np.log(x).mean()
    return optimize.brentq(lambda a: np.log(a) - special.digamma(a) - s, 1e-8, 1e12, xtol=1e-14)


def _nakagami(x):
    mu = _solve_shape(x ** 2)
    omega = np.mean(x ** 2)
    return lambda v: special.gammainc(mu, mu / omega * np.maximum(v, 0) ** 2)


def _standardize(x):
    """Location-scale families are fitted on z, where the optimizer is well scaled."""
    center, spread = x.mean(), x.std(ddof=1)
    return (x - center) / spread, center, spread


def _gev_quantile(prob, k):
    y = -np.log(prob)
    if abs(k) < np.finfo(float).eps:
        return -np.log(y)
    return (y ** (-k) - 1) / k


def _gev(x):
    """Generalized extreme value, following the steps of MATLAB gevfit()."""
    data = np.sort(x)
    n = data.size
    prob = (np.arange(n) + 0.5) / n

    def misfit(q):
        return 1 - np.corrcoef(data, _gev_quantile(prob, q[0]))[0, 1]

    k0 = _fminsearch(misfit, [0.0], tol=1e-4, max_evals=200)[0]
    sigma0, mu0 = np.polyfit(_gev_quantile(prob, k0), data, 1)
    if ((k0 < 0 and data[-1] > -sigma0 / k0 + mu0)
            or (k0 > 0 and data[0] < -sigma0 / k0 + mu0)):
        k0 = 0.0
        mu0, sigma0 = _extreme_value_params(data)

    def nll(q):
        k, log_sigma, mu = q
        z = (data - mu) / np.exp(log_sigma)
        if abs(k) <= np.finfo(float).eps:
            return n * log_sigma + np.sum(np.exp(-z) + z)
        if np.min(1 + k * z) <= 0:
            return np.inf
        lnu = np.log1p(k * z)
        return n * log_sigma + np.sum(np.exp(-(1 / k) * lnu)) + (1 + 1 / k) * np.sum(lnu)

    with np.errstate(over="ignore", invalid="ignore"):
        k, log_sigma, mu = _fminsearch(nll, [k0, np.log(sigma0), mu0])
    return lambda v: stats.genextreme.cdf(v, -k, loc=mu, scale=np.exp(log_sigma))


def _normal(x):
    mu, sigma = x.mean(), x.std(ddof=1)
    return lambda v: stats.norm.cdf(v, mu, sigma)


def _lognormal(x):
    logs = np.log(x)
    mu, sigma = logs.mean(), logs.std(ddof=1)
    return lambda v: stats.lognorm.cdf(v, sigma, scale=np.exp(mu))


def _gamma(x):
    a = _solve_shape(x)
    scale = x.mean() / a
    return lambda v: stats.gamma.cdf(v, a, scale=scale)


def _extreme_value_params(x):
    """(mu, sigma) of the Gumbel distribution for minima."""
    top, sd = x.max(), x.std()

    def equation(s):
        w = np.exp((x - top) / s)
        return np.sum(x * w) / np.sum(w) - x.mean() - s

    s = optimize.brentq(equation, sd * 1e-3, sd * 1e3, xtol=1e-14)
    return top + s * np.log(np.mean(np.exp((x - top) / s))), s


def _extreme_value(x):
    """Gumbel for minima (MATLAB 'ExtremeValue')."""
    mu, s = _extreme_value_params(x)
    return lambda v: stats.gumbel_l.cdf(v, loc=mu, scale=s)


def _weibull(x):
    z = x / x.max()
    logs = np.log(z)

    def equation(k):
        zk = z ** k
        return np.sum(zk * logs) / np.sum(zk) - 1 / k - logs.mean()

    k = optimize.brentq(equation, 1e-3, 1e8, xtol=1e-14)
    scale = x.max() * np.mean(z ** k) ** (1 / k)
    return lambda v: stats.weibull_min.cdf(v, k, scale=scale)


def _exponential(x):
    mean = x.mean()
    return lambda v: stats.expon.cdf(v, scale=mean)


def _t_location_scale(x):
    """Student t with location and scale, following MATLAB tlsfit()."""
    kurtosis = max(stats.kurtosis(x, fisher=False), 4)
    start = [np.median(x), 1.253 * np.mean(np.abs(x - x.mean())),
             2 * (2 * kurtosis - 3) / (kurtosis - 3)]

    def nll(q):
        mu, sigma, nu = q
        if sigma < 1e-6 or nu < 1e-6:
            return np.inf
        t = (x - mu) / sigma
        log_density = (-0.5 * (nu + 1) * np.log(nu + t ** 2)
                       + special.gammaln(0.5 * (nu + 1)) - special.gammaln(0.5 * nu)
                       + 0.5 * nu * np.log(nu) - np.log(sigma) - 0.5 * np.log(np.pi))
        return -np.sum(log_density)

    mu, sigma, nu = _fminsearch(nll, start)
    return lambda v: stats.t.cdf(v, nu, loc=mu, scale=sigma)


def _generalized_pareto(x):
    """Location fixed at zero, following MATLAB gpfit()."""
    data = np.sort(x)
    n = data.size
    mean, var = data.mean(), data.var(ddof=1)
    k0 = -0.5 * (mean ** 2 / var - 1)
    sigma0 = 0.5 * mean * (mean ** 2 / var + 1)
    if k0 < 0 and data[-1] >= -sigma0 / k0:
        k0, sigma0 = 0.0, mean

    def nll(q):
        k, log_sigma = q
        z = data / np.exp(log_sigma)
        if abs(k) <= np.finfo(float).eps:
            return n * log_sigma + z.sum()
        if not (k > 0 or z.max() < -1 / k):
            return np.inf
        return n * log_sigma + (1 + 1 / k) * np.sum(np.log1p(k * z))

    with np.errstate(over="ignore", invalid="ignore"):
        k, log_sigma = _fminsearch(nll, [k0, np.log(sigma0)])
    return lambda v: stats.genpareto.cdf(v, k, scale=np.exp(log_sigma))


def _logistic_params(x):
    z, center, spread = _standardize(x)

    def nll(q):
        return -np.sum(stats.logistic.logpdf(z, loc=q[0], scale=np.exp(q[1])))

    mu, log_s = _minimize(nll, [0.0, np.log(np.sqrt(3) / np.pi)])
    return center + spread * mu, spread * np.exp(log_s)


def _logistic(x):
    mu, s = _logistic_params(x)
    return lambda v: stats.logistic.cdf(v, loc=mu, scale=s)


def _log_logistic(x):
    mu, s = _logistic_params(np.log(x))

    def cdf(v):
        with np.errstate(divide="ignore", invalid="ignore"):
            return stats.logistic.cdf(np.log(v), loc=mu, scale=s)

    return cdf


# Same order as MATLAB: on equal RMSE the first one wins
DISTRIBUTIONS = {
    "Nakagami": _nakagami,
    "GeneralizedExtremeValue": _gev,
    "Normal": _normal,
    "Lognormal": _lognormal,
    "Gamma": _gamma,
    "ExtremeValue": _extreme_value,
    "Weibull": _weibull,
    "Exponential": _exponential,
    "tLocationScale": _t_location_scale,
    "GeneralizedPareto": _generalized_pareto,
    "Logistic": _logistic,
    "LogLogistic": _log_logistic,
}


def empirical_cdf(x):
    """MATLAB ecdf(): unique values, with the minimum repeated at probability 0."""
    values, counts = np.unique(x, return_counts=True)
    F = np.cumsum(counts) / x.size
    return np.concatenate([[0.0], F]), np.concatenate([values[:1], values])


def fit_distributions(x) -> dict:
    """Fit every distribution. Returns {name: (rmse, cdf)}."""
    x = np.asarray(x, dtype=float)
    Fe, values = empirical_cdf(x)
    fits = {}
    for name, fit in DISTRIBUTIONS.items():
        cdf = fit(x)
        fits[name] = (float(np.sqrt(np.mean((Fe - cdf(values)) ** 2))), cdf)
    return fits


def best_distribution(x):
    """Return (name, cdf) of the distribution with the lowest RMSE."""
    best_name, best_cdf, best_error = None, None, 1e12
    for name, (error, cdf) in fit_distributions(x).items():
        if error < best_error:
            best_name, best_cdf, best_error = name, cdf, error
    if best_name is None:
        raise ValueError("No distribution could be fitted")
    return best_name, best_cdf


# --------------------------------------------------------------------------
# Index
# --------------------------------------------------------------------------

def monthly_totals(dates, values):
    """Monthly sums from January of the first year to December of the last.

    Months without data sum zero, as in MATLAB. Index_SPI.m takes the year of
    the i-th block from the i-th RECORD (y(i)), so with daily data it repeats the
    first year; here each block uses its own year (docs/estado.md).
    """
    year, month, _ = date_parts(dates)
    values = np.asarray(values, dtype=float).ravel()
    values = np.where(np.isnan(values), 0.0, values)
    years = np.unique(year)
    if years[-1] - years[0] + 1 != years.size:
        raise ValueError("The series must have consecutive years")
    totals = np.array([values[(year == y) & (month == m)].sum()
                       for y in years for m in range(1, 13)])
    start = np.datetime64(f"{years[0]:04d}-01", "M")
    months = (start + np.arange(totals.size)).astype("datetime64[D]")
    return months, totals


def index_spi(dates, precipitation, size_step: int = 1) -> SPIResult:
    """SPI of a precipitation series.

    Params:
        dates         -- datetime64 array.
        precipitation -- Precipitation (mm).
        size_step     -- Months per period: 1, 2, 3, 6 or 12.
    """
    if size_step not in (1, 2, 3, 6, 12):
        raise ValueError("size_step must be 1, 2, 3, 6 or 12")
    periods = 12 // size_step

    months, data = monthly_totals(dates, precipitation)
    if size_step != 1:
        data = data.reshape(-1, size_step).sum(axis=1)
        months = months[::size_step]

    # Small noise to break ties; same generator and seed as MATLAB rng(1,"twister")
    data = data + np.random.RandomState(1).random_sample(data.size) * 0.2

    spi = np.full(data.size, np.nan)
    chosen = []
    for period in range(periods):
        index = np.arange(period, data.size, periods)
        xn = data[index]
        nonzero = xn[xn != 0]
        q = (xn.size - nonzero.size) / xn.size
        name, cdf = best_distribution(nonzero)
        chosen.append(name)
        spi[index] = stats.norm.ppf(q + (1 - q) * cdf(xn))

    return SPIResult(months, spi, drought_classes(spi), chosen)


def drought_classes(spi) -> np.ndarray:
    """Drought category of each SPI value (0 where SPI is NaN)."""
    spi = np.asarray(spi, dtype=float)
    classes = np.zeros(spi.shape)
    classes[spi >= 0] = 1
    classes[(0 > spi) & (spi >= -0.99)] = 2
    classes[(-0.99 > spi) & (spi >= -1.49)] = 3
    classes[(-1.49 > spi) & (spi >= -1.99)] = 4
    classes[spi < -1.99] = 5
    return classes

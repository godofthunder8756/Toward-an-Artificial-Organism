"""Exact rational generator and forward filters for the W1 two-stream world.

Fixed parameters from ACI_NEXT_EXPERIMENT_DECISION_v1.md:
  - Latent binary factors (X, Y) in {0, 1}^2, initial uniform prior 1/4 each.
  - Transition between observations: common flip C ~ Bern(1/5), private flips
    Dx ~ Bern(1/50), Dy ~ Bern(1/40); X' = X xor C xor Dx, Y' = Y xor C xor Dy.
  - 8 alternating observations (t=0,2,4,6 observe X; t=1,3,5,7 observe Y), each
    through independent BSC(1/5). Observe at state t, transition before t+1;
    NO transition after final observation t=7 before terminal queries.
  - Terminal queries: X_7, Y_7, XOR(X_7, Y_7).

All probabilities and risks use exact Python ``fractions.Fraction`` arithmetic.
"""
from __future__ import annotations

from fractions import Fraction
from typing import NamedTuple

P_COMMON = Fraction(1, 5)
P_PRIV_X = Fraction(1, 50)
P_PRIV_Y = Fraction(1, 40)
P_OBS_ERR = Fraction(1, 5)
HORIZON = 8

# Canonical state ordering: index s = 2*x + y -> (0,0)=0, (0,1)=1, (1,0)=2, (1,1)=3
STATES: tuple[tuple[int, int], ...] = ((0, 0), (0, 1), (1, 0), (1, 1))
OBS_STREAM: tuple[str, ...] = tuple("X" if t % 2 == 0 else "Y" for t in range(HORIZON))


def delta_probs() -> dict[tuple[int, int], Fraction]:
    """Exact distribution over (dX, dY) = (C xor Dx, C xor Dy)."""
    out: dict[tuple[int, int], Fraction] = {(0, 0): Fraction(0), (0, 1): Fraction(0),
                                             (1, 0): Fraction(0), (1, 1): Fraction(0)}
    for c, pc in ((0, 1 - P_COMMON), (1, P_COMMON)):
        for dx, pdx in ((0, 1 - P_PRIV_X), (1, P_PRIV_X)):
            for dy, pdy in ((0, 1 - P_PRIV_Y), (1, P_PRIV_Y)):
                out[(c ^ dx, c ^ dy)] += pc * pdx * pdy
    assert sum(out.values()) == 1
    return out


DELTA_PROBS = delta_probs()


def transition_matrix() -> tuple[tuple[Fraction, ...], ...]:
    """4x4 exact row-stochastic transition matrix T[s][s'] = P(s' | s)."""
    mat = []
    for x, y in STATES:
        row = []
        for x2, y2 in STATES:
            row.append(DELTA_PROBS[(x ^ x2, y ^ y2)])
        assert sum(row) == 1
        mat.append(tuple(row))
    return tuple(mat)


TRANSITION = transition_matrix()


def obs_likelihood(stream: str, obs: int) -> tuple[Fraction, ...]:
    """Exact vector P(obs | state=s) for stream in {'X', 'Y'} and obs in {0, 1}."""
    if stream not in ("X", "Y") or obs not in (0, 1):
        raise ValueError(f"Invalid observation spec: {stream}, {obs}")
    out = []
    for x, y in STATES:
        val = x if stream == "X" else y
        out.append(1 - P_OBS_ERR if obs == val else P_OBS_ERR)
    return tuple(out)


def check_simplex(dist: tuple[Fraction, ...]) -> None:
    if len(dist) != 4 or any(p < 0 for p in dist) or sum(dist) != 1:
        raise ValueError(f"Invalid 4-state probability simplex vector: {dist}")


def forward_step_joint(
    prior: tuple[Fraction, ...], stream: str, obs: int, do_transition: bool
) -> tuple[Fraction, tuple[Fraction, ...], tuple[Fraction, ...]]:
    """Bayes update on ``obs``, returning (P(obs|prior), posterior_after_obs, next_prior)."""
    lik = obs_likelihood(stream, obs)
    unnorm = tuple(prior[s] * lik[s] for s in range(4))
    p_obs = sum(unnorm)
    if p_obs <= 0:
        raise ValueError("Zero-probability observation encountered")
    post = tuple(u / p_obs for u in unnorm)
    check_simplex(post)
    if not do_transition:
        return p_obs, post, post
    nxt = tuple(
        sum(post[s] * TRANSITION[s][s2] for s in range(4))
        for s2 in range(4)
    )
    check_simplex(nxt)
    return p_obs, post, nxt


class MarginalCovState(NamedTuple):
    """Ordinary sufficient-state rival: (pX, pY, cov) with cov = p11 - pX * pY."""

    px: Fraction
    py: Fraction
    cov: Fraction

    def to_joint(self) -> tuple[Fraction, ...]:
        p11 = self.px * self.py + self.cov
        p10 = self.px - p11
        p01 = self.py - p11
        p00 = Fraction(1) - self.px - self.py + p11
        dist = (p00, p01, p10, p11)
        check_simplex(dist)
        return dist

    @classmethod
    def from_joint(cls, dist: tuple[Fraction, ...]) -> MarginalCovState:
        check_simplex(dist)
        px = dist[2] + dist[3]
        py = dist[1] + dist[3]
        cov = dist[3] - px * py
        return cls(px, py, cov)

    def forecasts(self) -> tuple[Fraction, Fraction, Fraction]:
        """Exact forecasts (pX, pY, pXOR) from (pX, pY, cov)."""
        pxor = self.px + self.py - 2 * (self.px * self.py + self.cov)
        return self.px, self.py, pxor


def step_marginal_cov(
    state: MarginalCovState, stream: str, obs: int, do_transition: bool
) -> tuple[Fraction, MarginalCovState, MarginalCovState]:
    """Closed-form exact update of (pX, pY, cov) without external table lookup.

    Reconstructs the 4-state law purely from (pX, pY, cov), applies Bayes rule
    for ``obs`` and the closed-form linear transition on (pX, pY, cov), and
    returns (P(obs|state), post_state, next_state).
    """
    # Exact observation update using only (px, py, cov)
    lik = obs_likelihood(stream, obs)
    j = state.to_joint()
    unnorm = tuple(j[s] * lik[s] for s in range(4))
    p_obs = sum(unnorm)
    post = MarginalCovState.from_joint(tuple(u / p_obs for u in unnorm))
    if not do_transition:
        return p_obs, post, post

    # Closed-form transition directly in (pX, pY, cov) coordinates:
    # Let a_x = 1 - 2*P(dX=1), a_y = 1 - 2*P(dY=1), a_xy = 1 - 2*P(dX xor dY = 1)
    # Wait: centered spins sX = 2X-1 (mean mX = 2pX-1), sY = 2Y-1 (mean mY = 2pY-1),
    # E[sX sY] = 1 - 2 pXOR = (2pX-1)(2pY-1) + 4 cov.
    # Under X' = X xor dX, Y' = Y xor dY:
    #   mX' = (1 - 2 P(dX=1)) * mX
    #   mY' = (1 - 2 P(dY=1)) * mY
    #   E[sX' sY'] = (1 - 2 P(dX != dY)) * E[sX sY]
    p_dx1 = DELTA_PROBS[(1, 0)] + DELTA_PROBS[(1, 1)]
    p_dy1 = DELTA_PROBS[(0, 1)] + DELTA_PROBS[(1, 1)]
    p_diff = DELTA_PROBS[(1, 0)] + DELTA_PROBS[(0, 1)]
    ax = 1 - 2 * p_dx1
    ay = 1 - 2 * p_dy1
    axy = 1 - 2 * p_diff

    mx = 2 * post.px - 1
    my = 2 * post.py - 1
    exy = mx * my + 4 * post.cov

    mx2 = ax * mx
    my2 = ay * my
    exy2 = axy * exy

    px2 = (1 + mx2) / 2
    py2 = (1 + my2) / 2
    cov2 = (exy2 - mx2 * my2) / 4
    nxt = MarginalCovState(px2, py2, cov2)
    nxt.to_joint()  # verify simplex legality
    return p_obs, post, nxt


def filter_time_factorized_step(
    px: Fraction, py: Fraction, stream: str, obs: int, do_transition: bool
) -> tuple[Fraction, Fraction, Fraction, Fraction]:
    """Diagnostic: filter that projects to independent marginals at EVERY tick."""
    dist = ((1 - px) * (1 - py), (1 - px) * py, px * (1 - py), px * py)
    _, post, nxt = forward_step_joint(dist, stream, obs, do_transition)
    post_px, post_py = post[2] + post[3], post[1] + post[3]
    nxt_px, nxt_py = nxt[2] + nxt[3], nxt[1] + nxt[3]
    return post_px, post_py, nxt_px, nxt_py


def joint_forecasts(dist: tuple[Fraction, ...]) -> tuple[Fraction, Fraction, Fraction]:
    px = dist[2] + dist[3]
    py = dist[1] + dist[3]
    pxor = dist[1] + dist[2]
    return px, py, pxor


def brier_expected(true_p: Fraction, forecast_q: Fraction) -> Fraction:
    """Exact conditional expected Brier score E[(Z - q)^2 | P(Z=1)=p]."""
    return true_p * (1 - forecast_q) ** 2 + (1 - true_p) * (forecast_q ** 2)


__all__ = [
    "DELTA_PROBS", "HORIZON", "OBS_STREAM", "P_COMMON", "P_OBS_ERR",
    "P_PRIV_X", "P_PRIV_Y", "STATES", "TRANSITION", "MarginalCovState",
    "brier_expected", "check_simplex", "filter_time_factorized_step",
    "forward_step_joint", "joint_forecasts", "obs_likelihood",
    "step_marginal_cov",
]

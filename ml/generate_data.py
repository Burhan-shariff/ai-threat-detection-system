"""Synthetic labeled training data that matches the app's CSV columns.

This is NOT real network traffic. It is generated from simple, documented
patterns, with deliberate overlap so the model makes some mistakes:
  - "hard normals": benign backups, busy hosts and users who mistype passwords
  - "stealthy attacks": low-and-slow brute force, quiet scans, small exfiltration
label: 0 = normal, 1 = suspicious
"""
import numpy as np
import pandas as pd

PROTOCOLS = ["TCP", "UDP", "HTTP", "HTTPS", "SSH", "DNS"]


def make_dataset(n=6000, attack_rate=0.12, seed=42):
    rng = np.random.default_rng(seed)
    n_attack = int(n * attack_rate)
    n_normal = n - n_attack
    rows = []

    for _ in range(n_normal):
        r = dict(protocol=rng.choice(PROTOCOLS, p=[.2, .1, .2, .2, .1, .2]),
                 duration=rng.uniform(0.3, 40),
                 bytes_sent=rng.lognormal(np.log(5000), 1.0),
                 failed_logins=rng.poisson(0.25),
                 connections=1 + rng.poisson(6), label=0)
        kind = rng.random()
        if kind < 0.02:    # benign backup / large transfer
            r.update(bytes_sent=rng.lognormal(np.log(700_000), 0.5),
                     duration=rng.uniform(20, 40), connections=1 + rng.poisson(2))
        elif kind < 0.035:  # busy but benign host
            r.update(connections=int(rng.integers(35, 110)))
        elif kind < 0.05:  # forgetful user
            r.update(protocol=rng.choice(["SSH", "HTTPS", "HTTP"]),
                     failed_logins=int(rng.integers(3, 7)))
        rows.append(r)

    for i in range(n_attack):
        kind = i % 3
        stealthy = rng.random() < 0.22
        if kind == 0:      # brute force
            r = dict(protocol=rng.choice(["SSH", "HTTP", "HTTPS"]),
                     duration=rng.uniform(1, 40), bytes_sent=rng.lognormal(np.log(2000), 0.8),
                     failed_logins=int(rng.integers(3, 6)) if stealthy else 3 + rng.poisson(7),
                     connections=1 + rng.poisson(5))
        elif kind == 1:    # scan / flood
            r = dict(protocol=rng.choice(["TCP", "UDP"]),
                     duration=rng.uniform(0.1, 3), bytes_sent=rng.lognormal(np.log(400), 0.7),
                     failed_logins=rng.poisson(0.2),
                     connections=int(rng.integers(30, 60)) if stealthy else int(rng.integers(60, 400)))
        else:              # exfiltration
            r = dict(protocol=rng.choice(["TCP", "HTTPS", "HTTP"]),
                     duration=rng.uniform(15, 40),
                     bytes_sent=rng.uniform(200_000, 600_000) if stealthy
                     else rng.lognormal(np.log(1_200_000), 0.6),
                     failed_logins=rng.poisson(0.2), connections=1 + rng.poisson(3))
        r["label"] = 1
        rows.append(r)

    df = pd.DataFrame(rows)
    df["duration"] = df["duration"].round(1)
    df["bytes_sent"] = df["bytes_sent"].astype(int).clip(lower=50)
    df["failed_logins"] = df["failed_logins"].astype(int)
    df["connections"] = df["connections"].astype(int).clip(lower=1)
    return df.sample(frac=1, random_state=seed).reset_index(drop=True)

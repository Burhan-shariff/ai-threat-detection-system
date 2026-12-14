"""Milestone 4: turn raw event fields into the numeric features the model uses."""
import pandas as pd

PROTOCOLS = ["TCP", "UDP", "HTTP", "HTTPS", "SSH", "DNS"]
NUMERIC = ["duration", "bytes_sent", "failed_logins", "connections"]
FEATURE_COLUMNS = (NUMERIC + ["bytes_per_connection"]
                   + [f"proto_{p}" for p in PROTOCOLS])


def build_features(df):
    """DataFrame with protocol + NUMERIC columns -> DataFrame of FEATURE_COLUMNS."""
    out = pd.DataFrame(index=df.index)
    for col in NUMERIC:
        out[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    out["bytes_per_connection"] = out["bytes_sent"] / out["connections"].clip(lower=1)
    proto = df["protocol"].astype(str).str.upper()
    for p in PROTOCOLS:
        out[f"proto_{p}"] = (proto == p).astype(int)
    return out[FEATURE_COLUMNS]

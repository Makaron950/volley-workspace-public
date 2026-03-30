import re
import numpy as np
import pandas as pd


def set_phase_from_score(sh, sa):
    """
    Określa fazę seta na podstawie wyniku:
      0-10, 11-19, 20+
    """
    try:
        s = max(int(sh), int(sa))
    except Exception:
        return "0-10"
    if s <= 10:
        return "0-10"
    if s <= 19:
        return "11-19"
    return "20+"


def ensure_combo_columns(df_in: pd.DataFrame) -> pd.DataFrame:
    """
    Upewnia się, że w df jest sensownie uzupełniona kolumna 'combination'.

    Źródła (w tej kolejności):
      1) istniejąca kolumna 'combination' (nie nadpisujemy nie-NaN)
      2) 'code'
      3) 'custom'

    W każdym z pól szukamy wzorca kombinacji (X5, V6, PP, PR, K1, K7, itp.).
    """
    if df_in is None or df_in.empty:
        return df_in

    df2 = df_in.copy()

    # Upewnij się, że kolumna istnieje
    if "combination" not in df2.columns:
        df2["combination"] = pd.NA

    # Regex dopasowujący typowe kody: X5, X6, X1, X2, XC, XP, XB, X7, X8, V5, V6, V8, VC, PP, PR, KE, K1, K2, K7
    pat = re.compile(r"(XP|XB|XC|X[125678C]|V[568C]|PP|PR|KE|K1|K2|K7)")

    def _pick_from_row(row):
        # Jeżeli już mamy kombinację – zostaw ją
        existing = row.get("combination", pd.NA)
        if existing is not None and not pd.isna(existing) and str(existing).strip():
            return existing
        # Spróbuj z code, potem custom
        for col_name in ("code", "custom"):
            val = row.get(col_name, None)
            if val is None or (isinstance(val, float) and pd.isna(val)):
                continue
            s = str(val).upper()
            m = pat.search(s)
            if m:
                return m.group(1)
        return pd.NA

    mask = df2["combination"].isna() | (df2["combination"].astype(str).str.strip() == "")
    if mask.any():
        df2.loc[mask, "combination"] = df2.loc[mask].apply(_pick_from_row, axis=1)

    return df2

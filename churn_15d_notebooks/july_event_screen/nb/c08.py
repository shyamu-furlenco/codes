# =============================================================================
#  FULL LIST: saved as CSV next to this notebook (open it from the workspace, or download the table below), then the top
#  events of each kind. Columns are explained in the event-screen cell
# =============================================================================
COLS = ["kind", "family", "signal", "circular", "churners_did", "stayers_did", "churner_%", "stayer_%", "diff_pp", "lift",
        "churn_if_done_%", "early_churner_%", "early_stayer_%", "early_lift", "times_churner", "times_stayer", "days_churner",
        "days_stayer", "first_day_churner", "first_day_stayer", "days_before_request_churner", "p", "q", "early_q"]
OUT = SCREEN[COLS].rename_axis("event").reset_index()
try:
    OUT.to_csv(CSV_PATH, index=False)
    print(f"saved {len(OUT)} events to {CSV_PATH}")
except Exception as e:                                       # workspace files not writable here: use the table's download
    print(f"could not save the CSV ({type(e).__name__}); download it from the table below")
display(OUT)

show = ["family", "churner_%", "stayer_%", "diff_pp", "lift", "churn_if_done_%", "early_lift", "first_day_churner", "first_day_stayer",
        "days_before_request_churner", "signal"]
ok = (S["kind"] == "customer action") & (S["signal"] != "too rare")
print(f"\nCHURNER-LEANING customer actions, NOT circular, by lift (base churn share {base:.1f}%):")
print(S[ok & ~S["circular"] & S["signal"].str.startswith("churner")].sort_values("lift", ascending=False)[show].head(40).to_string())
print("\nCHURNER-LEANING already in the EARLY view (before the last 14 days), not circular, by early lift:")
print(S[ok & ~S["circular"] & (S["signal"] == "churner-leaning")].sort_values("early_lift", ascending=False)[show].head(30).to_string())
print("\nSTAYER-LEANING customer actions, by lift (lowest first):")
print(S[ok & (S["signal"] == "stayer-leaning")].sort_values("lift")[show].head(40).to_string())
print("\nMESSAGES and RESPONSES:")
print(S[S["kind"] != "customer action"][show].to_string())

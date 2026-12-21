"""Run the whole backend:  python run_all.py   (add --audit to also run the sanity checks)"""
import sys
import step1_pitcher_data, step2_comps, step3_team_league_data

if __name__ == "__main__":
    step1_pitcher_data.main()
    step2_comps.main()
    step3_team_league_data.main()
    if "--audit" in sys.argv:
        import audit_projections
        audit_projections.main()
    print("\nDone. JSON for the site: pitcher_data.json (D), rotation_data.json (R), team_data.json (T), league_data.json (LD)")

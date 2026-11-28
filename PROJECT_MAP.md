# Project map

| File or folder | What it does |
|---|---|
| run_all.py | Runs pipeline steps 1, 3, 4 and 5 |
| pipeline/step1_find_stations.py | Lists stations near Mumbai |
| pipeline/step2_choose_stations.py | Picks stations (run only to change them) |
| pipeline/step3_download_data.py | Downloads daily data |
| pipeline/step4_clean_data.py | Flags bad days, never fills |
| pipeline/step5_test_forecast.py | Compares models with the baseline |
| app/Home.py | Latest readings page |
| app/pages/ | The other website pages |
| data/raw/ | Untouched downloads |
| data/clean/ | Cleaned data and station settings |
| models_saved/ | Model comparison results |
| tests/ | Automatic checks |
| pipeline/experiment_models.py | Practice test of extra models (not part of run_all.py) |
| pipeline/experiment_add_navi.py | Builds station settings with Navi Mumbai (experiment) |
| pipeline/experiment_tuning.py | Tunes boosting on practice months (experiment) |

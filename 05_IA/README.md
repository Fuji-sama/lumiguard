# AI (tasks 6.1, 6.2, 6.3)

Run from anywhere (the scripts find the folders by themselves):

    python 04_Donnees/generation/generate_dataset.py   -> 04_Donnees/processed/dataset_lumiguard.csv
    python 05_IA/src/train_and_export.py               -> 05_IA/models/model_rf.h
                                                          05_IA/tests/test_vectors.json
                                                          06_Mesures/resultats/metrics_wp6.json

Needs numpy and pandas. The data is simulated (seed 42, 20 sessions, split by session).
The header size in metrics_wp6.json changes a little between Windows and Linux (line endings).
Integrated into the ESP32 firmware: `model_rf.h` is copied to `03_Simulation/edge/include/model_rf.h` and called by `03_Simulation/edge/src/sketch.cpp` (`rf_predict_raw()`).

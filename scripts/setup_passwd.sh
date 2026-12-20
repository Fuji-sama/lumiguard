#!/bin/bash
# Creates the MQTT password file (never committed to Git).
# Usage: ./scripts/setup_passwd.sh   (run from the project root, Docker must be running)
set -e
F=03_Simulation/fog/mosquitto/passwd
touch $F
for U in edge fog dashboard; do
  read -s -p "Password for MQTT user '$U': " P; echo
  docker run --rm -v "$(pwd)/03_Simulation/fog/mosquitto:/m" eclipse-mosquitto:2 \
    mosquitto_passwd -b /m/passwd "$U" "$P"
done
echo "Done: $F created. Put the same passwords in your .env file."

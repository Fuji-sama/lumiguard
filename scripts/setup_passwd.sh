#!/bin/bash
F=03_Simulation/fog/mosquitto/passwd
touch $F
for U in edge fog dashboard; do
  read -s -p "password for $U: " P; echo
  docker run --rm -v "$(pwd)/03_Simulation/fog/mosquitto:/m" eclipse-mosquitto:2 mosquitto_passwd -b /m/passwd $U "$P"
done

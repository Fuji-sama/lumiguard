#!/usr/bin/env bash
# Builds the final ZIP from the current git tag/commit (excludes .git and ignored files)
set -e
git archive --format=zip --output=lumiguard_equipe04.zip HEAD
echo "Created lumiguard_equipe04.zip"

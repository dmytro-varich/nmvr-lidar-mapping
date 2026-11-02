#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

# Define directories
PX4_WORLDS_DIR="/PX4-Autopilot/Tools/simulation/gz/worlds"
WORKSPACE_WORLDS="/workspace/worlds"

echo "=== Starting Worlds Configuration for PX4 SITL & Gazebo Harmonic ==="

# -------------------------------------------------------------------------
# 1. Download and link Rubicon World from Gazebo Fuel
# -------------------------------------------------------------------------
echo "[1/2] Processing Rubicon World from Gazebo Fuel..."

FUEL_URL="https://fuel.gazebosim.org/1.0/unz/worlds/Rubicon%20World"

# Download the world using Gazebo Fuel tool (ignores error if already cached)
gz fuel download -u "$FUEL_URL" || echo "Fuel download finished or already present."

# Locate the downloaded rubicon.sdf file inside the local Gazebo cache
RUBICON_SDF=$(find ~/.gz/fuel -name "*.sdf" | grep -i "rubicon" | head -n 1)

if [ -n "$RUBICON_SDF" ]; then
    # Create a symbolic link in the PX4 worlds directory
    ln -sf "$RUBICON_SDF" "$PX4_WORLDS_DIR/rubicon.sdf"
    echo "-> Rubicon world successfully symlinked to $PX4_WORLDS_DIR/rubicon.sdf"
else
    echo "-> WARNING: Rubicon SDF file could not be found in the local cache."
fi

# -------------------------------------------------------------------------
# 2. Link custom user worlds structured as directories (e.g., Silverton/Silverton.world)
# -------------------------------------------------------------------------
echo "[2/2] Processing custom world directories from $WORKSPACE_WORLDS..."

if [ -d "$WORKSPACE_WORLDS" ]; then
    # Loop through each subdirectory in /workspace/worlds/
    for world_dir in "$WORKSPACE_WORLDS"/*/; do
        if [ -d "$world_dir" ]; then
            dir_name=$(basename "$world_dir")
            
            # Find the .world file inside the world directory
            found_world=$(find "$world_dir" -maxdepth 1 -name "*.world" | head -n 1)
            
            if [ -n "$found_world" ]; then
                world_filename=$(basename "$found_world")
                
                # Create a symbolic link in the PX4 worlds directory pointing directly to the .world file
                ln -sf "$found_world" "$PX4_WORLDS_DIR/$world_filename"
                echo "-> Symlinked world package [$dir_name]: $world_filename"
            else
                echo "-> WARNING: No .world file found inside directory $dir_name"
            fi
        fi
    done
else
    echo "-> WARNING: Directory $WORKSPACE_WORLDS does not exist. Skipping custom worlds."
fi

echo "=== Worlds configuration completed successfully! ==="

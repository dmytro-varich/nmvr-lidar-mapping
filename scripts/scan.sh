#!/usr/bin/env bash
set -e

usage() {
    cat <<'EOF'
Usage: scripts/scan.sh start [world [pose]] [--plan name] [--output name]
       scripts/scan.sh save <map-name>
       scripts/scan.sh view <map-name>

Run from WSL or Linux. World defaults to "default"; pose is x,y,z,roll,pitch,yaw.
Available worlds: default, forest, walls, Silverton.
Choose a plan from missions/ or create one in QGroundControl.
After landing, save to results/<name>.ot and open it in RViz.
EOF
}

fail() { printf '%s\n' "$*" >&2; exit 1; }

map_name() {
    local name=${1%.ot}
    [[ $name =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] ||
        fail 'Choose a map name with letters, digits, hyphens or underscores.'
    printf '%s\n' "$name"
}

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
inside=false
if [[ ${1:-} == --container ]]; then
    inside=true
    shift
fi

case ${1:-} in
    -h|--help) usage; exit 0 ;;
    start)
        args=("$@")
        shift
        world=default
        pose=
        plan=
        name=
        if [[ -n ${1:-} && $1 != --* ]]; then world=$1; shift; fi
        if [[ -n ${1:-} && $1 != --* ]]; then pose=$1; shift; fi
        [[ $world =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] || fail 'Invalid Gazebo world name.'
        while (( $# )); do
            (( $# >= 2 )) || fail "Missing value for $1."
            case $1 in
                --plan)
                    plan=${2%.plan}
                    [[ $plan =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ && -f missions/$plan.plan ]] ||
                        fail "Plan not found in missions/: $2"
                    ;;
                --output) name=$(map_name "$2") ;;
                *) fail "Unknown option: $1" ;;
            esac
            shift 2
        done
        set -- "${args[@]}"
        ;;
    save|view)
        (( $# == 2 )) || { usage >&2; exit 2; }
        name=$(map_name "$2")
        ;;
    *) usage >&2; exit 2 ;;
esac

if ! $inside; then
    container=${NMVR_CONTAINER:-nmvr_mapping}
    docker container inspect "$container" >/dev/null 2>&1 || fail 'Create the container first: ./scripts/container.sh up'
    tty=()
    if [[ $1 == start || $1 == view ]]; then
        docker start "$container" >/dev/null
        if [[ -t 0 && -t 1 ]]; then
            tty=(-it)
        fi
    fi
    if [[ -n ${plan:-} ]]; then
        plan_path="$PWD/missions/$plan.plan"
        if command -v wslpath >/dev/null; then plan_path=$(wslpath -w "$plan_path"); fi
        printf 'QGroundControl > Plan View > Open: %s\n' "$plan_path"
    fi
    exec docker exec "${tty[@]}" "$container" bash /workspace/scripts/scan.sh --container "$@"
fi

source /opt/ros/jazzy/setup.bash
px4_dir=/PX4-Autopilot
px4_build=$px4_dir/build/px4_sitl_default
px4_sim=$px4_dir/Tools/simulation/gz
px4_worlds=$px4_sim/worlds
px4_listener=$px4_build/bin/px4-listener
px4_mavlink=$px4_build/bin/px4-mavlink

check_output() {
    local path="results/$1.ot"
    [[ ! -e $path && ! -L $path ]] || fail "Map already exists: $path"
}

octomap_executable() {
    local prefix
    prefix=$(ros2 pkg prefix octomap_server) || return
    printf '%s/lib/octomap_server/%s\n' "$prefix" "$1"
}

save_map() (
    local name=$1 temp_dir saver
    check_output "$name"
    saver=$(octomap_executable octomap_saver_node)
    mkdir -p results
    # Save the completed map without overwriting an existing one.
    temp_dir=$(mktemp -d "$PWD/results/.save-XXXXXX")
    trap 'rm -f -- "$temp_dir/map.ot"; rmdir -- "$temp_dir"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    timeout --foreground -k 5s 120s "$saver" --ros-args -p full:=true -p "octomap_path:=$temp_dir/map.ot" ||
        fail 'Save failed. Check that the scan is still running.'
    awk '/^size [1-9][0-9]*$/ { has_nodes=1 } /^data$/ { exit } END { exit !(has_nodes && $0 == "data") }' \
        "$temp_dir/map.ot" || fail 'OctoMap did not write a nonempty tree.'
    ln -T -- "$temp_dir/map.ot" "results/$name.ot"
    printf 'Saved: results/%s.ot\n' "$name"
)

view_map() (
    local name=$1 server
    [[ -s results/$name.ot ]] || fail "Map not found: results/$name.ot"
    [[ -n ${DISPLAY:-} ]] || fail 'RViz needs a graphical desktop with DISPLAY set.'
    # Starting the node directly lets us stop it together with RViz.
    server=$(octomap_executable octomap_server_node)
    "$server" --ros-args -r __ns:=/saved_map -p "octomap_path:=$PWD/results/$name.ot" -p frame_id:=world &
    local server_pid=$!
    trap 'kill -TERM "$server_pid" 2>/dev/null || true; wait "$server_pid" || true' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    if [[ -d /usr/lib/wsl/lib ]]; then
        export LD_LIBRARY_PATH="/usr/lib/wsl/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    fi
    rviz2 -d "$PWD/rviz/saved_map.rviz"
)

connect_qgc() {
    local host attempt
    host=$(getent ahostsv4 host.docker.internal | awk 'NR == 1 {print $1}')
    if [[ -z $host ]]; then
        printf 'Cannot resolve host.docker.internal for QGroundControl.\n' >&2
        return 1
    fi

    # Forward telemetry from the container to QGroundControl on Windows.
    for attempt in {1..20}; do
        if timeout --foreground 2s "$px4_mavlink" stop -u 18570; then
            if timeout --foreground 4s "$px4_mavlink" start -x -u 18570 -o 14550 -t "$host" -r 4000000 -f; then
                printf 'QGroundControl: sending MAVLink to Windows (%s:14550).\n' "$host"
                return 0
            fi
            timeout --foreground 4s "$px4_mavlink" start -x -u 18570 -r 4000000 -f || true
            return 1
        fi
        sleep 0.25
    done
    return 1
}

watch_flight() {
    local flag=$1 name=$2 state=waiting status landed landing_id handled_landing= result
    set +m
    while true; do
        status=$(timeout --foreground 1s "$px4_listener" vehicle_land_detected -n 1 </dev/null 2>/dev/null) || status=
        landed=$(awk '$1 == "landed:" {print tolower($2); exit}' <<< "$status")
        case "$state:$landed" in
            waiting:true|waiting:1)
                if [[ ${NMVR_HOST_PLATFORM:-wsl} == wsl ]]; then
                    connect_qgc || printf 'Could not redirect the PX4 GCS link to Windows.\n' >&2
                fi
                state=ready
                printf 'Ready. Waiting for PX4 takeoff.\n'
                ;;
            ready:false|ready:0|flying:false|flying:0)
                if [[ $state == ready ]]; then printf 'Takeoff detected. Recording LiDAR.\n'; fi
                state=flying
                touch "$flag"
                if [[ $world == Silverton ]]; then
                    status=$(timeout --foreground 1s "$px4_listener" vehicle_status -n 1 </dev/null 2>/dev/null) || status=
                    # The PX4 Land mode has value 18. Skip missions and failsafes.
                    landing_id=$(awk '
                        $1 == "nav_state_timestamp:" { id = $2 }
                        $1 == "nav_state:" && $2 == 18 { land = 1 }
                        $1 == "nav_state_user_intention:" && $2 == 18 { requested = 1 }
                        $1 == "failsafe:" && (tolower($2) == "false" || $2 == "0") { normal = 1 }
                        END { if (land && requested && normal) print id }
                    ' <<< "$status")
                    if [[ -n $landing_id && $landing_id != "$handled_landing" ]]; then
                        result=0
                        python3 scripts/silverton_landing_pad.py "$px4_listener" "$scene" "$landing_id" || result=$?
                        if [[ $result != 2 ]]; then handled_landing=$landing_id; fi
                    fi
                fi
                ;;
            flying:true|flying:1)
                rm -f -- "$flag"
                printf 'Landing detected. Saving results/%s.ot ...\n' "$name"
                sleep 1  # OctoMap is still processing the final scans.
                save_map "$name"
                view_map "$name"
                return
                ;;
            flying:) rm -f -- "$flag" ;;
        esac
        sleep 0.25
    done
}

start_world() (
    local launch_scene=$scene
    # For a local world, also look for resources next to its SDF file.
    export GZ_SIM_RESOURCE_PATH="${scene%/*}:$PWD/models:$px4_worlds:$px4_sim/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
    if [[ -f $px4_build/gz_env.sh ]]; then source "$px4_build/gz_env.sh"; fi
    cd -- "${scene%/*}"
    if [[ $world == Silverton ]]; then
        # Add sensor systems and a flat launch pad above the slope.
        launch_scene="$flight_dir/Silverton.world"
        local sensors=()
        grep -q 'gz-sim-air-pressure-system' "$scene" || sensors+=('<plugin filename="gz-sim-air-pressure-system" name="gz::sim::systems::AirPressure"/>')
        grep -q 'gz-sim-magnetometer-system' "$scene" || sensors+=('<plugin filename="gz-sim-magnetometer-system" name="gz::sim::systems::Magnetometer"/>')
        local pad='<model name="survey_launch_pad"><static>true</static><pose>0 0 1.5 0 0 0</pose><link name="pad"><collision name="surface"><geometry><box><size>4 4 0.2</size></box></geometry></collision><visual name="surface"><geometry><box><size>4 4 0.2</size></box></geometry></visual></link></model>'
        sed "/<world name=\"Silverton\">/a\        ${sensors[*]} $pad" "$scene" > "$launch_scene"
    fi
    exec gz sim -r "$launch_scene"
)

start_px4() (
    local bridge_prefix bridge_pid
    # -T replaces the symlink without creating another link inside the model.
    ln -sfnT -- "$PWD/models/x500_custom" "$px4_sim/models/x500_custom"
    bridge_prefix=$(ros2 pkg prefix ros_gz_bridge)
    "$bridge_prefix/lib/ros_gz_bridge/parameter_bridge" '/lidar/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked' &
    bridge_pid=$!
    trap 'kill "$bridge_pid" 2>/dev/null || true; wait "$bridge_pid" 2>/dev/null || true' EXIT

    cd -- "$px4_dir"
    # A smaller waypoint acceptance radius limits corner cutting in SITL.
    PX4_GZ_WORLD="$world" PX4_SYS_AUTOSTART=4001 PX4_SIM_MODEL=gz_x500_custom PX4_PARAM_NAV_ACC_RAD=2 \
        PX4_GZ_MODEL_POSE="${pose:-0,0,0,0,0,0}" "$px4_build/bin/px4"
)

case $1 in
    start)
        name=${name:-${world}_$(date +%Y%m%d_%H%M%S)}
        check_output "$name"
        overlay=/opt/nmvr/install/setup.bash
        [[ -f $overlay ]] || overlay=install/container/setup.bash
        [[ -f $overlay ]] || fail 'Mapping build is missing. Run ./scripts/container.sh up to build the image.'
        [[ -x $px4_listener && -x $px4_mavlink ]] || fail "PX4 SITL is not built: $px4_build"
        source "$overlay"
        vendor=/opt/ros/jazzy/opt
        export PYTHONPATH="$vendor/gz_msgs_vendor/lib/python:$vendor/gz_transport_vendor/lib/python${PYTHONPATH:+:$PYTHONPATH}"
        python3 -c 'import nmvr_lidar_mapping.gazebo_pose_tf' ||
            fail 'Cannot load the Gazebo pose node. Check the Jazzy Gazebo Python bindings.'

        for scene in "$PWD/worlds/$world/$world.world" "$PWD/worlds/$world/$world.sdf" \
            "$PWD/worlds/$world.sdf" "$px4_worlds/$world.sdf"; do
            [[ ! -f $scene ]] || break
        done
        [[ -f $scene ]] || fail "Gazebo world not found: $world"
        if [[ $world == Silverton ]]; then pose=${pose:-0,0,2,0,0,0}; fi
        if [[ -z $plan ]]; then
            printf 'QGroundControl: open an existing plan or create one using inspect_world.py.\n'
        fi
        printf 'This flight will save to results/%s.ot\n' "$name"
        flight_dir=$(mktemp -d)
        flag="$flight_dir/record"
        export GZ_PARTITION="nmvr-${flight_dir##*/}"
        # PX4 waits for Gazebo even if the ROS bridge has already published the clock topic.
        export PX4_GZ_STANDALONE=1
        # PX4 stays in the foreground; stop the other processes when it exits.
        set -m
        start_world &
        world_pid=$!
        ros2 launch nmvr_lidar_mapping mapping_frames.launch.py "world:=$world" "capture_flag:=$flag" &
        mapping_pid=$!
        watch_flight "$flag" "$name" &
        monitor_pid=$!
        trap 'kill -TERM -- "-$monitor_pid" 2>/dev/null || true
              kill -TERM -- "-$world_pid" 2>/dev/null || true
              kill -INT -- "-$mapping_pid" 2>/dev/null || true
              wait "$monitor_pid" "$mapping_pid" "$world_pid" 2>/dev/null || true
              rm -f -- "$flag" "$flight_dir/Silverton.world"; rmdir -- "$flight_dir"' EXIT
        start_px4
        ;;
    save) save_map "$name" ;;
    view) view_map "$name" ;;
esac

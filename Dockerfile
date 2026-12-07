# syntax=docker/dockerfile:1
FROM osrf/ros:jazzy-desktop-full

ARG DEBIAN_FRONTEND=noninteractive
ARG PX4_REV=9941e2f769980fe19dbf74791c12e809058baa20
ARG BUILD_JOBS=4
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Install core build utilities, ROS 2 Jazzy bridge/transport packages, and OctoMap server.
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    sudo \
    python3-colcon-common-extensions \
    python3-pip \
    ros-jazzy-ros-gz \
    ros-jazzy-gz-msgs-vendor \
    ros-jazzy-gz-transport-vendor \
    ros-jazzy-octomap-server && \
    rm -rf /var/lib/apt/lists/*

# Clone and build the exact PX4 Autopilot revision used in verified flights without starting simulation.
WORKDIR /PX4-Autopilot
RUN git init && \
    git remote add origin https://github.com/PX4/PX4-Autopilot.git && \
    git fetch --depth 1 origin "$PX4_REV" && \
    git checkout --detach FETCH_HEAD && \
    git submodule update --init --recursive --depth 1 --jobs "$BUILD_JOBS"

# Pin NumPy and pandas versions to avoid ABI/API conflicts during PX4 setup.
RUN printf 'numpy==1.26.4\npandas<3\n' > /tmp/px4-constraints.txt && \
    mv Tools/setup/test-requirements.txt /tmp/px4-test-requirements.txt && \
    PIP_CONSTRAINT=/tmp/px4-constraints.txt bash Tools/setup/ubuntu.sh --no-sim-tools --no-nuttx && \
    mv /tmp/px4-test-requirements.txt Tools/setup/test-requirements.txt && \
    rm -f /tmp/px4-constraints.txt && \
    rm -rf /var/lib/apt/lists/*

# Build PX4 SITL and Gazebo plugins, then verify key binaries exist.
RUN source /opt/ros/jazzy/setup.bash && \
    make -j"$BUILD_JOBS" px4_sitl && \
    cmake --build build/px4_sitl_default --target px4_gz_plugins --parallel "$BUILD_JOBS" && \
    test -x build/px4_sitl_default/bin/px4-listener && \
    test -x build/px4_sitl_default/bin/px4-mavlink

# Install GStreamer dependencies required by camera-enabled PX4 Gazebo worlds and build GstCameraSystem.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgstreamer1.0-dev \
    libgstreamer-plugins-base1.0-dev \
    gstreamer1.0-plugins-good && \
    rm -rf /var/lib/apt/lists/* && \
    source /opt/ros/jazzy/setup.bash && \
    cmake -S . -B build/px4_sitl_default && \
    cmake --build build/px4_sitl_default --target GstCameraSystem --parallel "$BUILD_JOBS"

# Copy the standalone ROS package and build it with a merged install layout.
COPY src/nmvr_lidar_mapping /tmp/nmvr/src/nmvr_lidar_mapping
WORKDIR /tmp/nmvr
RUN source /opt/ros/jazzy/setup.bash && \
    colcon build --merge-install --install-base /opt/nmvr/install

# Install Pillow for reading elevation maps prior to generating the landing pad.
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-pil && \
    rm -rf /var/lib/apt/lists/*

# Keep the container running for interactive sessions or attached commands.
WORKDIR /workspace
CMD ["sleep", "infinity"]
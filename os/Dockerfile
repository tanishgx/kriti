# syntax=docker/dockerfile:1
# Builds the Kriti OS disk image. Use os/build.sh, or from the repository root:
#   docker build -f os/Dockerfile --platform linux/amd64 -o out .
#
# Behind a proxy that re-signs HTTPS, add --secret id=ca,src=your-ca-bundle.crt

ARG OLLAMA_VERSION=0.40.26
# Set to anything to leave the models out. The PC downloads them itself, once.
ARG KRITI_LITE=
FROM ollama/ollama:${OLLAMA_VERSION} AS ollama
# Processor only. The graphics card libraries are 4 GB and need extra drivers.
RUN rm -rf /usr/lib/ollama/*cuda* /usr/lib/ollama/vulkan /usr/lib/ollama/include

# The models, downloaded once and built into the image. gemma4 is the brain. In
# our tests on a calculator, qwen3-vl:4b-instruct found the right button 4 times
# out of 4, and Opensky's own default, the 2b one, never clicked at all.
#
# This stage and "pack" only make data, so they run on the building computer's own
# processor. On an Apple Silicon Mac just the rest has to be emulated.
FROM --platform=$BUILDPLATFORM ollama/ollama:${OLLAMA_VERSION} AS models
ARG KRITI_MODEL=gemma4
ARG KRITI_VISION_MODEL=qwen3-vl:4b-instruct
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt \
    set -e; export OLLAMA_MODELS=/models; mkdir -p /models; \
    ollama serve >/tmp/log 2>&1 & \
    until ollama list >/dev/null 2>&1; do sleep 1; done; \
    for m in "$KRITI_MODEL" "$KRITI_VISION_MODEL" nomic-embed-text; do ollama pull "$m" || exit 1; done; \
    chown -R 990:990 /models

FROM --platform=$BUILDPLATFORM ubuntu:24.04 AS models-lite
RUN mkdir /models && chown 990:990 /models
FROM models${KRITI_LITE:+-lite} AS chosen-models

FROM node:22-slim AS opensky
# Reviewed at this commit (v0.9.22). Read the changes before moving it.
ADD https://github.com/saadkamal/opensky.git#5a99f75c46dd0f80e3e13f8b35ebadc15e056ae8 /opt/opensky
WORKDIR /opt/opensky
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt \
    NODE_EXTRA_CA_CERTS=/etc/ssl/certs/ca-certificates.crt npm ci --omit=dev --ignore-scripts --no-audit --no-fund \
 && rm -rf docs design test .git

# The system itself.
FROM ubuntu:24.04 AS rootfs
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      linux-image-generic-hwe-24.04 linux-firmware initramfs-tools zstd \
      systemd systemd-sysv systemd-boot-efi systemd-resolved systemd-timesyncd dbus dbus-user-session libpam-systemd polkitd \
      network-manager wpasupplicant wireless-regdb ca-certificates curl iproute2 iputils-ping \
      sudo kbd console-setup locales bash-completion less nano vim-tiny git htop file unzip man-db w3m \
      python3 python3-pip python3-blessed python3-requests python3-psutil python3-pil python3-numpy \
      python3-apscheduler python3-pyperclip xclip \
      xvfb openbox xdotool ffmpeg xdg-utils fonts-dejavu-core fonts-noto-color-emoji \
      mousepad galculator pcmanfm epiphany-browser adwaita-icon-theme librsvg2-common \
 && rm -rf /var/lib/apt/lists/*
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt \
    pip install --break-system-packages --no-cache-dir sqlite-vec ddgs
COPY --from=opensky /usr/local/bin/node /usr/local/bin/node
COPY --from=opensky /opt/opensky /opt/opensky
COPY --from=ollama /usr/bin/ollama /usr/bin/ollama
COPY --from=ollama /usr/lib/ollama /usr/lib/ollama
COPY os/rootfs/ /
COPY *.py LICENSE /opt/kriti/
COPY assets /opt/kriti/assets
ARG KRITI_MODEL=gemma4
ARG KRITI_VISION_MODEL=qwen3-vl:4b-instruct
RUN set -e; \
    chmod 755 /usr/local/bin/kriti* /usr/local/lib/kriti/firstboot; \
    printf 'KRITI_MODEL=%s\nKRITI_VISION_MODEL=%s\n' "$KRITI_MODEL" "$KRITI_VISION_MODEL" >> /etc/environment; \
    useradd --system --uid 990 --user-group --home-dir /var/lib/ollama --shell /usr/sbin/nologin ollama; \
    useradd --create-home --shell /bin/bash --groups sudo,netdev kriti; \
    passwd --lock root; userdel --remove ubuntu 2>/dev/null || true; \
    mkdir -p /efi /var/lib/ollama/models; chown -R ollama:ollama /var/lib/ollama; \
    sed -i 's|</applications>|<application class="*"><maximized>yes</maximized></application></applications>|' /etc/xdg/openbox/rc.xml; \
    grep -q '<maximized>yes' /etc/xdg/openbox/rc.xml; \
    /usr/lib/x86_64-linux-gnu/glib-2.0/glib-compile-schemas --strict /usr/share/glib-2.0/schemas; \
    sed -i 's/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen; locale-gen; echo LANG=en_US.UTF-8 > /etc/default/locale; \
    printf 'CHARMAP="UTF-8"\nCODESET="Uni2"\nFONTFACE="Terminus"\nFONTSIZE="16"\n' > /etc/default/console-setup; \
    printf 'network:\n  version: 2\n  renderer: NetworkManager\n' > /etc/netplan/01-kriti.yaml; chmod 600 /etc/netplan/01-kriti.yaml; \
    touch /etc/NetworkManager/conf.d/10-globally-managed-devices.conf; \
    sed -i 's/^NAME=.*/NAME="Kriti OS"/; s/^PRETTY_NAME=.*/PRETTY_NAME="Kriti OS (Ubuntu 24.04 base)"/' /usr/lib/os-release; \
    systemctl set-default multi-user.target; \
    systemctl enable kriti-firstboot kriti-display kriti-windows ollama NetworkManager; \
    systemctl disable NetworkManager-wait-online.service || true; \
    systemctl mask systemd-networkd-wait-online.service; \
    truncate -s 0 /etc/machine-id; \
    echo 'RESUME=none' > /etc/initramfs-tools/conf.d/resume; update-initramfs -u -k all

FROM --platform=$BUILDPLATFORM ubuntu:24.04 AS pack
RUN apt-get update && apt-get install -y --no-install-recommends dosfstools mtools e2fsprogs fdisk
COPY os/make-image /make-image
ARG KERNEL_ARGS=
# The system and models are mounted, not copied: they are 15 GB. Docker manages
# hostname, hosts and resolv.conf itself during a build, so they're written here.
RUN --mount=type=bind,from=rootfs,target=/rootfs,rw \
    --mount=type=bind,from=chosen-models,source=/models,target=/rootfs/var/lib/ollama/models \
    echo kriti > /rootfs/etc/hostname \
 && printf '127.0.0.1 localhost\n127.0.1.1 kriti\n::1 localhost\n' > /rootfs/etc/hosts \
 && ln -sf ../run/systemd/resolve/stub-resolv.conf /rootfs/etc/resolv.conf \
 && KERNEL_ARGS="$KERNEL_ARGS" bash /make-image /out/kriti-os.img

FROM scratch
COPY --from=pack /out/ /

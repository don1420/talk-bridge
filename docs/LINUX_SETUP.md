# Linux setup

This build uses GTK 4.12 or newer and libadwaita 1.5 or newer. Ubuntu 24.04, Debian 13 and
current Fedora/Arch releases are suitable.

## 1. Install system packages

On Ubuntu or Debian:

```sh
sudo apt update
sudo apt install -y python3-venv python3-gi python3-gi-cairo \
    gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-plugins-good \
    gstreamer1.0-pulseaudio
```

On Fedora:

```sh
sudo dnf install -y python3-gobject python3-cairo gtk4 libadwaita \
    gstreamer1-plugins-base gstreamer1-plugins-good
```

On Arch Linux:

```sh
sudo pacman -S --needed python-gobject python-cairo gtk4 libadwaita \
    gst-plugins-base gst-plugins-good gtk4-layer-shell
```

## 2. Create the Python environment

From the repository root:

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

The `--system-site-packages` option lets the environment use the system PyGObject packages.

## 3. Run the application

```sh
./tools/run-dev.sh
```

The development launcher creates or repairs `.venv`, downloads the speech models when needed and
starts NowCaption from this checkout.

## 4. Install the translation model

The translation package is never downloaded automatically.

1. Open **More options**.
2. Open **Translation**.
3. Press **Download** under **Language model**.
4. Wait for the status to become **Installed**.

The model is an English-to-Ukrainian Argos Translate package. After installation, translation
works without internet access. No recognized text or audio is sent to a remote service.

To remove it, open **Translation** and press **Remove**.

## 5. Enable translation

In **More options -> Translation**:

- Turn on **Enable translation**.
- Select **Original**, **Translation** or **Both**.
- Keep the source language at **English** and target language at **Ukrainian**.

Settings persist in `~/.config/nowcaption/settings.ini`. The Argos package is stored in the
Argos data directory, normally `~/.local/share/argos-translate/packages`.

## Troubleshooting

- **GTK or libadwaita is too old:** use a supported distribution or update its desktop packages.
- **PyGObject cannot import:** make sure `python3-gi` and the GTK/libadwaita introspection packages
  are installed, then recreate `.venv`.
- **The model download fails:** check the network, then try **Download** again. A model that is
  already installed is not downloaded again.
- **No audio is captured:** verify that PulseAudio/PipeWire audio and GStreamer plugins are
  available. The original NowCaption speech recognition must work before enabling translation.
- **Translation is unavailable:** the original captions continue to display. Check the application
  log for the detailed Argos error.

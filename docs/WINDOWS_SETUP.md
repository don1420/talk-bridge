# Windows setup

The desktop application is Linux-only because NowCaption uses GTK 4, libadwaita and Linux audio
capture. A native Windows build is not provided. On Windows 11, the supported route is WSL2 with
Ubuntu 24.04 and WSLg.

## 1. Install WSL2 and Ubuntu

Open PowerShell as Administrator:

```powershell
wsl --install -d Ubuntu-24.04
```

Reboot if Windows requests it, then open **Ubuntu 24.04** from the Start menu. Complete the Linux
user setup.

WSLg provides the graphical environment for Linux GTK applications on Windows 11. Windows 10
without WSLg is not a supported setup for the graphical application.

## 2. Install Linux dependencies inside Ubuntu

In the Ubuntu terminal:

```sh
sudo apt update
sudo apt install -y python3-venv python3-gi python3-gi-cairo \
    gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 gstreamer1.0-plugins-good \
    gstreamer1.0-pulseaudio
```

## 3. Get the source and create the environment

Keep the repository in the WSL filesystem for better performance:

```sh
cd ~
git clone https://github.com/don1420/talk-bridge.git
cd talk-bridge
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

If the repository is already available from Windows, it can be opened through `/mnt/c/...`, but
the WSL filesystem is recommended.

## 4. Run the application

```sh
./tools/run-dev.sh
```

The GTK window should open through WSLg. If it does not, verify that WSLg is available and that
the Ubuntu distribution is running under WSL2.

## 5. Install and enable translation

The Argos model is downloaded only on explicit request:

1. Open **More options -> Translation**.
2. Press **Download**.
3. After the status says **Installed**, turn on **Enable translation**.
4. Choose **Original**, **Translation** or **Both**.

After the package is installed, disconnecting from the network does not disable translation.
Argos Translate is offline; no translated text or audio is sent to an external service.

The package is stored in the WSL user's Argos data directory, normally
`~/.local/share/argos-translate/packages`. Use **Remove** in the Translation page to delete it.

## Windows-specific limitations

- Native Windows audio capture and a native GTK4 application are not implemented.
- WSL2 audio support depends on WSLg and the Windows/WSL audio configuration.
- The application may need an XDG desktop session under WSLg to show a window correctly.
- For production use on Windows, run the Linux build in WSL2 rather than expecting a native
  Windows executable.

# Gaming on KittyLinux

KittyLinux is set up for games from the start: its own [`linux-kitty`](kernel.md) kernel with the BORE scheduler, process priorities that favour
games (`ananicy-cpp`), `ntsync` for faster Windows games, and zram so games don't stutter when memory
gets full.

## Get the gaming apps

```
sudo kitty-suite -gaming
```

This installs:

| App | What it's for |
|---|---|
| **Steam** | Steam games, and Windows games through Proton |
| **Heroic** | Epic Games, GOG and Amazon games (from Flathub) |
| **Lutris** | Games from other stores, emulators, old installers |
| **Bottles** | Windows programs in separate, tidy Wine setups (from Flathub) |
| **ProtonPlus** | Installs other Proton versions, like GE-Proton (from Flathub) |
| **Sober** | Roblox (from Flathub) |
| **Prism Launcher** | Minecraft: Java Edition |
| **Wine, winetricks, protontricks, umu-launcher** | Run and fix Windows games by hand |
| **Gamescope** | A small compositor for games: scaling, frame limits, HDR |
| **MangoHud** and **GOverlay** | The FPS / temperature overlay, and a window to set it up |
| **GameMode** | Speeds up the CPU and more while a game runs |

It also adds you to the `gamemode` group and runs `khwd` to check your drivers. Restart afterwards.

KittyLinux also has the packages `kittylinux-gaming-apps` (the gaming apps without Flatpaks) and
`kittylinux-gaming-meta` (only the libraries Windows games need). They become installable with
`pacman` from the [KittyLinux repository](repository.md): `sudo pacman -S kittylinux-gaming-apps`.

## Steam and Proton

Proton lets Steam run Windows games. Turn it on for every game in **Steam → Settings → Compatibility →
Enable Steam Play for all other titles**.

To check whether a game works before you buy it, look it up on [ProtonDB](https://www.protondb.com).
If a game doesn't start, try a different Proton version: right-click the game → **Properties →
Compatibility**, and pick another one, or **GE-Proton** after installing it with ProtonPlus.

Useful launch options (right-click → Properties → **Launch options**):

| Launch option | Does |
|---|---|
| `mangohud %command%` | Shows the FPS overlay |
| `gamemoderun %command%` | Runs the game with GameMode |
| `gamescope -f -- %command%` | Runs the game inside Gamescope, full screen |
| `PROTON_ENABLE_WAYLAND=1 %command%` | Lets newer Proton versions draw directly on Wayland |

You can combine them: `gamemoderun mangohud %command%`.

KittyLinux's own Proton build (Proton-Kitty) arrives in phase 4.

## Graphics drivers

`khwd` picks the drivers for your graphics card:

| Card | Driver |
|---|---|
| AMD Radeon | Mesa with RADV (Vulkan), the best Linux gaming driver |
| Intel | Mesa with ANV (Vulkan), plus video decoding |
| NVIDIA GTX 16xx, RTX 20xx and newer | NVIDIA's own driver with open kernel modules (`nvidia-open-dkms`) |
| Older NVIDIA cards | The open nouveau driver (slower; older NVIDIA drivers come later) |

Check what it found, or install drivers again after changing cards:

```
khwd --list
sudo khwd -a
```

**NVIDIA:** the driver is built for each installed kernel (DKMS), so kernel updates take a little
longer. If the screen stays black after an update, see [Troubleshooting](troubleshooting.md#black-screen-after-an-nvidia-update).

Check that Vulkan works:

```
vulkaninfo --summary
```

## Anti-cheat

Many games with Easy Anti-Cheat or BattlEye work through Proton, **if the game's makers allow Linux**.
Some don't, and those won't run on any Linux. Check [Are We Anti-Cheat Yet?](https://areweanticheatyet.com)
before you buy a game with anti-cheat.

## Roblox

Roblox doesn't make a Linux version. **Sober** (installed by `kitty-suite -gaming`) runs the Android
version of Roblox, and works well for most games. Vinegar runs Roblox Studio through Wine. Neither is
made by Roblox, so things can break after Roblox updates.

## Tips

- **Shader compilation stutter:** let Steam process shaders before playing (**Settings → Downloads →
  Shader Pre-caching**, turn on background processing).
- **Laptop with two GPUs:** start a game on the fast GPU with `DRI_PRIME=1 %command%` (AMD), or with
  `prime-run %command%` after `sudo pacman -S nvidia-prime` (NVIDIA).
- **Controllers:** Xbox and PlayStation controllers work out of the box over USB and Bluetooth.
  Steam Input handles the rest.

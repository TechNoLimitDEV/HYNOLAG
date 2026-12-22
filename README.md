**English** · [Русский](README.ru.md)

<div align="center">
  <img src="assets/icon.png" width="92" height="92" alt="HYNOLAG logo">
  <h1>HYNOLAG</h1>
  <p><strong>High No Lag</strong> · Find the route that gives you the most consistent response on Hypixel</p>
  <p>Windows 10 and 11 x64　 ·　 Minecraft Java　 ·　 English / Русский</p>
  <h3><a href="https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/HYNOLAG-Windows-x64.zip">Download HYNOLAG for Windows</a></h3>
  <p><a href="https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest">Latest release</a>　·　<a href="#installation">Install</a>　·　<a href="#examples">Ping examples</a>　·　<a href="#troubleshooting">Troubleshooting</a></p>
</div>

![HYNOLAG route selection. Toronto is the closest reference node to Moscow in this list. The globe shows the path and the bottom panel separates the estimate from measured Pong.](docs/route.png)

**Start with Test network.** In about a minute, HYNOLAG shows how quickly the Minecraft server list responds from your PC. If your usual connection takes a long detour, you can compare it with routes through the US or Canada. HYNOLAG measures the direct route again at the end so you can see whether the improvement held up.

> [!IMPORTANT]
> **Download only [HYNOLAG-Windows-x64.zip](https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/HYNOLAG-Windows-x64.zip).** It contains one installer with Python, Qt and the city database included. Your first test requires no VPN, GitHub account or Minecraft password.

> [!WARNING]
> **Close Minecraft before comparing routes.** Signing into Hypixel from a shared VPN address may trigger a security lock. Read the [Hypixel forum discussion](https://hypixel.net/threads/vpn-usage.2534033/) and [official account security guidance](https://support.hypixel.net/hc/en-us/articles/23957902741394-How-to-Handle-Suspicious-Activity-Account-Blocks-and-Keep-Your-Account-Secure). HYNOLAG can test the server list while you stay signed out.

**Language** · English is selected on first use. Click **Русский** at the top of Setup or the desktop window to switch to Russian. Use **English** to switch back. In [CMD](#cmd), type **2** and press Enter for Russian. All three interfaces remember the same preference for your Windows profile. Windows controls the language of system dialogs. Node names match Windscribe.

## Quick navigation

| I want to… | Go to |
| --- | --- |
| Get started from a ZIP file | [Download and install](#installation) |
| Check latency without changing connections | [First test](#first-test) |
| Find a city, region or nearby point | [Choose a region](#region) |
| Try a different path | [Compare routes](#comparison) |
| Understand the numbers | [Read the results](#results) |
| See what 150 ms to 100 ms would take | [Examples and limits](#examples) |
| Learn how to get new versions | [Automatic updates](#updates) |
| Fix a problem | [Troubleshooting](#troubleshooting) |

## Installation

### 1. Download the Windows file

Select [**Download for Windows**](https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/HYNOLAG-Windows-x64.zip). Wait for the download to finish. In most browsers, **Ctrl + J** opens Downloads. Click the folder icon beside the file to find it in Explorer.

If you opened the Releases page, expand **Assets** under the latest version. Look for the exact filename in the first row below.

| Filename | What it contains |
| --- | --- |
| **HYNOLAG-Windows-x64.zip** | The Windows installer for players |
| Source code (zip) or Source code (tar.gz) | Project files for developers. These do not include a built installer |
| HYNOLAG.update, update.json, update.sigstore.json | The package, manifest and verification data the updater fetches for you |
| SHA256SUMS.txt | A checksum to help you verify the downloaded ZIP |

### 2. Extract and open

1. Right-click **HYNOLAG-Windows-x64.zip**.
2. Select **Extract All…** and then **Extract**.
3. In the new folder, double-click **HYNOLAG-Setup.exe**. If Explorer hides filename extensions, look for **HYNOLAG-Setup** with the type **Application**.

### 3. Choose a drive

![Windows Setup with a drive selector, custom folder option, desktop shortcut and Install and launch button](docs/setup.png)

- **Want the simplest setup?** Keep the suggested folder and desktop shortcut. Click **Install and launch**.
- **Prefer a different drive?** Open the drive list, choose a drive such as D and check the path underneath.
- **Keep your apps beside your games?** Select **Browse…** and choose a folder you can write to. Setup creates its own subfolder there.
- **How much space do I need?** Leave a few gigabytes free. Updates keep the previous version and the new version on disk together. Older folders are retained.

The installer extracts the program and opens it. Next time, use the **HYNOLAG** desktop shortcut. If you skipped the shortcut, open **HYNOLAG.exe** in the installation folder. You can delete the copy of Setup in Downloads.

<details>
<summary><strong>Windows shows an unknown publisher. How can I check the file?</strong></summary>

This installer has no Windows Authenticode publisher signature. Keep Windows security and antivirus protection on. Check that the download came from **TechNoLimitDEV/HYNOLAG**. If you do not trust the source, leave the file closed.

For an additional check, open the folder containing the ZIP, type `powershell` in the Explorer address bar and press Enter. Run this command.

~~~powershell
Get-FileHash .\HYNOLAG-Windows-x64.zip -Algorithm SHA256
~~~

Compare the **Hash** field with [SHA256SUMS.txt](https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/SHA256SUMS.txt) for the same release. Uppercase and lowercase letters are equivalent. If the values differ, do not open the file. A match can identify an intact download. You still need to trust the source.

</details>

## Region

![First launch with city and region search, coordinate input, a list of world cities and a rotatable globe](docs/region.png)

1. Start typing in **City, region or 55.76, 37.62**. Try `Moscow`, `Москва` or `Toronto`.
2. Choose a matching result. If several places share a name, check the country code and whether the entry represents a city or a region.
3. Click **Select region** or double-click the row you want.
4. To choose another place, click **← Region** at the upper left on the second screen.

<details>
<summary><strong>See a search example and learn why a local node can show 0 ms</strong></summary>

![Search for Toronto where the player and the example node share a city](docs/search.png)

When both ends use the same city centre, the map may show 0 km and 0.0 ms. That reflects the coordinate calculation. Wi-Fi, access networks and equipment add latency even across the street. Use **Test network** to measure your connection.

</details>

The offline index includes **223,424 GeoNames city and settlement records**, **4,556 Natural Earth administrative regions** and additional IANA points. It covers every continent, including Antarctica. The short list on first launch is a set of examples. Individual settlements or spelling variants may be missing. Search works without asking Windows for your location.

**City missing?** Try another spelling or the closest city. Alternatively, enter approximate latitude and longitude, in that order. Use a decimal point within each number and a comma between them. For central Moscow, try `55.76, 37.62`. A home address is unnecessary.

## First test

**Keep your normal connection for the first run.** If you want a direct baseline, check that your VPN is already off. Test network uses the active connection on your PC.

1. Close Minecraft. Pause downloads and large file synchronisation.
2. Select your city and click **Test network** below the node list.
3. Wait for 12 attempts spaced roughly five seconds apart. A slow connection can take longer than a minute.
4. Read the median, p90 and reply count in the results window. To keep a copy, click **Save CSV** and select a folder.

You can stop here. Try the same test using Wi-Fi and Ethernet, or in the morning and evening. Change one thing at a time so the result is easier to interpret.

## Comparison

### Why try a node?

A node is an intermediate computer that can forward your traffic. Its provider might have a shorter path to the next network. The extra hop can also add delay. HYNOLAG tests the complete path to the Minecraft status response before comparing it with your usual connection.

![Tokyo as the origin with Seattle first in the reference list by distance](docs/pacific.png)

Drag the globe to rotate it. Double-click to centre the selected route. The line links the cities for orientation. Actual fibre cables follow different paths.

### Set up optional VPN testing

This feature needs the [Windscribe desktop client for Windows](https://windscribe.com/download) and a personal account. HYNOLAG supports the [free plan](https://windscribe.com/features/use-for-free). Windscribe controls server availability, regional access and data allowances. A browser extension alone cannot provide this integration.

1. **Close the game.** If you control the PC through Remote Desktop, wait until you have local access. Network changes may interrupt your session.
2. Click **Find available nodes**. If the client is missing, HYNOLAG offers to start installation with WinGet where available, or opens the official site. Review any installation prompts and sign in yourself.
3. Keep Windscribe open with the VPN disconnected. Your password stays with Windscribe.
4. Return to HYNOLAG and select **Refresh nodes**. Look for **Windscribe list** under the city. **Reference list** means availability has yet to be verified.
5. Pick a node and select **Compare routes**. Review the proposed cities in the confirmation window. Continue only if temporary changes to this PC's connection are acceptable.
6. Leave both apps open for several minutes. Avoid manual VPN changes and downloads during the test.

**What happens automatically?** HYNOLAG measures your direct route, tests the selected node and up to two additional nearby cities, checks that temporary connections are closed and repeats the direct test. If too few replies arrive in the first series, the VPN stays off.

**Need to stop?** Click **Stop** and wait for the pending request to finish. If the program closes unexpectedly, check the VPN status in Windscribe. Keep VPN security features enabled.

### Which apps change routes?

A VPN can affect **the entire PC**, including Discord, your browser and background services. These also use your data allowance. To isolate diagnostics, read [Windscribe's guide to split tunnelling on Windows](https://windscribe.com/knowledge-base/articles/how-to-enable-split-tunneling-on-windows).

In Inclusive mode, include the process performing the test. For the desktop app that is **HYNOLAG-Client.exe** inside the active `app-…` folder. Its path may change after an update. If only that process is included, Minecraft keeps its existing path. Some split tunnel modes prevent HYNOLAG from confirming that the local socket address changed.

**Connect** activates the selected node after separate confirmation. Closing HYNOLAG leaves that connection active. Use **Disconnect** or disconnect in Windscribe to return to the usual network. For account safety, restore your regular connection before signing into Hypixel.

<details>
<summary><strong>Why are there ten examples? Which ones are in Canada?</strong></summary>

| Country | Reference examples |
| --- | --- |
| Canada · CA | Toronto / The 6, Toronto / Comfort Zone |
| United States · US | New York / Empire, New York / Inside Job, Seattle / Cobain, Los Angeles / Dogg, Atlanta / Peachtree, Dallas / BBQ, Miami / Snow, Miami / Vice |

A city may have several named nodes. After a refresh, the app shows recognised US and Canadian locations reported by the client. It filters out marked paid, disabled and unrecognised entries. The app recognises 39 node cities across both countries, including Montreal, Calgary, Vancouver and Ottawa. Availability depends on your plan and the current list. The ten examples alone grant no VPN access.

</details>

## Results

Start with the **median Pong**, then check **p90** and the reply count. A connection with a lower median and frequent spikes can still feel worse.

| Display | How to read it |
| --- | --- |
| Node and distance | The intermediate city and the great-circle distance between the two map points |
| Min. RTT to node | Estimated round trip over an ideal fibre path at 200,000 km/s. The onward path from the node to the game server is excluded |
| Pong Hypixel | Median of the first measurement series. A dash before the test means there is no measurement yet |
| Median | Middle of the sorted successful replies. Lower means a faster typical response |
| p90 | With 12 successful replies, this is the second-highest result. Useful for spotting recurring spikes |
| 11 out of 12 | One request failed to return a valid response in time. Rate limits or service availability can also cause this |
| Retest | The node passed the filters. Run another test at a different time. The app leaves the choice of whether to connect to you |

**Moscow example.** The first screenshot shows about 7,484 km to Toronto. The calculation gives 2 × 7,484 / 200,000 seconds, or 74.8 ms. That covers only the ideal round trip to the city of the node. Your real traffic passes through your router, carriers, cable routes and other equipment. Toronto can come first by distance while New York wins on measured latency.

<details>
<summary><strong>How HYNOLAG selects a candidate</strong></summary>

- One resolved IPv4 address for `mc.hypixel.net` is used throughout the comparison. HYNOLAG uses [Minecraft Java Server List Ping](https://minecraft.wiki/w/Java_Edition_protocol/Server_List_Ping). Timing starts after the status response, when the Ping is sent. TCP connection time is recorded separately.
- Each eligible series needs at least 11 replies out of 12 and a stable local socket address. The direct runs must share an address, and the candidate must use a different one. This limited check for a change of network cannot prove which path Minecraft takes.
- A difference greater than 10 ms between the two direct medians invalidates the comparison.
- A candidate must beat **each** direct median by at least 5 ms. Its p90 can be at most 3 ms worse, its peak at most 15 ms worse and its successful reply count at least as high as in each direct series.
- Lowest median wins among eligible candidates. Lower p90 breaks ties. The reported gain uses the faster direct median. These are practical filters for a small sample. The app does not establish statistical significance.

</details>

## Examples

**How high does my ping have to be for this to help?** There is no cutoff. Even at 200 ms, a detour can add more delay. Going from 150 to 100 ms would require saving 50 ms. Reaching 80 ms would require saving 70 ms. We have yet to demonstrate either gain with HYNOLAG on a home connection in Moscow.

### What players have reported

These are individual accounts using other routing tools. Methods and conditions vary. **There are no published HYNOLAG gameplay benchmarks yet.**

| Origin and route | Before | After | Change |
| --- | ---: | ---: | ---: |
| [Europe with ExitLag](https://hypixel.net/threads/is-exitlag-bannable.5811116/) | 150 ms | 110 ms | −40 ms, about 27% |
| [Singapore via Tokyo](https://hypixel.net/threads/how-i-found-the-fastest-route-across-the-internet-to-sweat-in-block-games.6156385/) | ≈250 ms | ≈220 ms | −30 ms |
| [Singapore via Phoenix in the same experiment](https://hypixel.net/threads/how-i-found-the-fastest-route-across-the-internet-to-sweat-in-block-games.6156385/) | ≈250 ms | ≈340 ms | +90 ms, worse |

### How the app evaluates results

These are illustrative numbers. The first row matches an [automated test](tests/test_routes.py). Assume all other checks pass unless stated otherwise.

| Direct before | Via node | Direct after | Decision |
| ---: | ---: | ---: | --- |
| 151 ms | 135 ms | 151 ms | Retest this candidate. Median gain of 16 ms |
| 150 ms | 147 ms | 151 ms | Only 3 ms faster. Stay direct |
| 150 ms | 123 ms | 150 ms | With two direct peaks of 170 ms and a node spike to 300 ms, the node is rejected |
| 150 ms | 130 ms | 170 ms | Direct controls drifted by 20 ms. Try again later |

**For a 150 ms Wi-Fi connection in Moscow**, run two direct tests close to the router. If possible, repeat over Ethernet on the same PC. If the median stays similar but p90 drops, you have reduced spikes. Compare routes under the most stable conditions, repeat in the evening and keep the CSV files. Server list latency cannot measure hit registration, game tick rate or FPS.

## CMD

Open the installation folder and run **HYNOLAG-CMD.exe**. If all you see is a desktop shortcut, right-click it and select **Open file location**. Choose a language first. Type **1** for English, **2** for Russian or press **Enter** to keep the current language. A separate mode menu follows.

**First run in English** · Press **1**, then **Enter** at the language prompt. At the next menu type **3** and press **Enter**. These are the three lines to look for.

~~~text
1. Automatically test free Windscribe nodes in the US and Canada
2. Manually compare any available connection
3. Measure only, keeping network settings unchanged
~~~

| Mode | Action |
| --- | --- |
| 1 | Automatic Windscribe test. Enter up to three node numbers separated by spaces or accept the suggested selection from the client list. Use the desktop app for distance-based selection |
| 2 | Manual comparison. The app tells you when to connect and disconnect an available node yourself |
| 3 | Measure the current network only. Recommended for your first run |

Read each prompt before typing **1** to approve temporary changes. At a consent prompt, **Enter** declines. CMD saves CSV files beside the active **HYNOLAG-CLI.exe**. If you updated automatically from 0.2.0, open that executable directly inside the current `app-…` folder. The older installation has no CMD entry point in its root folder.

## Updates

Starting with 0.2.0, the installed desktop app checks [GitHub Releases](https://github.com/TechNoLimitDEV/HYNOLAG/releases) on launch and every six hours while open. Checks are deferred during tests or while connected through the launcher. CMD checks before showing its mode menu. For 0.1.x, install the current ZIP once.

1. The app compares versions. For a newer release it verifies the GitHub manifest signature through Sigstore, the build origin, the package size and SHA-256.
2. It extracts the release into a separate directory and tests that it starts. Watch the message at the top of the window. Hover over a shortened message to read it in full.
3. The next normal launch from the shortcut opens the new version. No update button, manual download or interruption to a match is required. If verification fails, the current version stays active and the app retries later.

There is no always-on service when the app is closed. Leave a few gigabytes available. Old version folders are retained. If space is tight, save your reports, install the current release in a new folder and confirm it opens before deleting the old installation.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| The ZIP contains lots of .py files | That is the source archive. Download the [Windows installer ZIP](https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/HYNOLAG-Windows-x64.zip) |
| The window is in Russian | Click **English** at the top. If disabled, wait for the test to finish or disconnect the node you activated through the app |
| Setup cannot finish | Check free space and write permissions. Choose a folder under your user profile. Extract the installer before opening it |
| My city is missing or the wrong place is selected | Start with two letters, try another spelling and check the country. Enter approximate coordinates if needed |
| Pong shows a dash | Select a city and run **Test network**. Selecting a node only changes the map estimate |
| No replies or DNS error | Check internet access, then try the Minecraft server list with the VPN off. The network needs IPv4 and outbound TCP 25565. Consult your network administrator if restricted |
| No nodes or a sign-in prompt | Open Windscribe desktop, sign in, disconnect the active VPN and refresh nodes. For an incompatible client format, try manual mode 2 in CMD |
| Unstable results or no candidate | Pause downloads, check Wi-Fi and split tunnelling, then repeat over Ethernet. Your direct route may already be best |
| VPN stayed on after exit | Open Windscribe and disconnect manually. Do this before signing into the game |
| Update deferred | Check system time, GitHub access, disk space and write permission. Reopen the shortcut later. For recurring failures install the latest official ZIP |
| Lower ping but hits still feel delayed | Check p90 spikes and FPS. Server processing and match conditions can affect how actions register |

### Data and privacy

City search runs locally. Tests use DNS and connections to Hypixel. Updates use GitHub. Those services see the connecting address. VPN traffic passes through the VPN provider. HYNOLAG never asks for a Minecraft password or uploads reports to the developer.

CSV includes route, sample number, TCP and Pong times in milliseconds and the error stage (`tcp`, `status` or `pong`). The separator is a semicolon. Socket IP addresses are omitted. Inspect your file before sharing it.

**Need help?** [Open an issue](https://github.com/TechNoLimitDEV/HYNOLAG/issues/new) in English or Russian. Include the app version, Windows version, connection type, steps and error text. Keep home addresses, IPs, passwords and tokens private.

**Uninstall.** Disconnect the VPN, close HYNOLAG and save any CSV files you want to keep elsewhere. Delete the installation folder and desktop shortcut. The language preference is stored in `%LOCALAPPDATA%\HYNOLAG\language.txt`. Windscribe is installed and removed separately.

## Development

Setup uses C# and WPF/XAML. The desktop app uses Python and Qt Widgets through PySide6. Both desktop and console share the network and comparison code. The [Windscribe CLI](https://github.com/Windscribe/Desktop-App/blob/master/skills/windscribe-cli/SKILL.md) integration expects a supported English status format. To run from source, use Windows x64, Python 3.12 and PowerShell.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
python tools/places.py
python -m unittest discover -s tests -v
python launcher.py
~~~

For the console run `python routes.py` or `CMD.cmd`. Use `python tools/screens.py` to capture both desktop languages. Local Windows packaging in PowerShell 7 requires .NET Framework 4.x with WPF, GitHub CLI and a clean build directory. Run `./installer/build.ps1`. The base map is included. Regenerating it with `tools/atlas.py` requires QGIS, GDAL, Pillow and tzdata.

For a new release, increment `VERSION` in [version.py](version.py). On the main branch the [Windows launcher workflow](https://github.com/TechNoLimitDEV/HYNOLAG/actions/workflows/windows.yml) runs tests, smoke-tests Setup and CMD, attests the manifest, verifies an upgrade and publishes the new version. A separate job tests the public download on a clean Windows runner. Screenshots are generated during the build without connecting to the game.

### Commercial use

HYNOLAG operates no relay network. Users bring their own Windscribe accounts. Before commercial distribution, check [Windscribe terms](https://windscribe.com/terms), secure the relevant permissions and review [component and data licences](NOTICES.md). The package includes no right to resell the VPN service. This is an independent project with no official affiliation with Hypixel, Mojang, Microsoft or Windscribe.

[Back to guide](#quick-navigation) · [Русский](README.ru.md) · [Download for Windows](https://github.com/TechNoLimitDEV/HYNOLAG/releases/latest/download/HYNOLAG-Windows-x64.zip)

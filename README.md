# Wajeeha Text-to-3D

A desktop app that turns a **text description or an image into an editable 3D model**, using Sandflow's
**Dust** models (2B / 4B / 9B) running **locally in LM Studio** (GGUF, CPU).

Dust doesn't output a mesh - it writes a short **Sand3D Python program** (named parts, real
dimensions). Wajeeha sends your prompt text or an image to LM Studio, then runs that program on your CPU with
Blender's `bpy` to build the model, render a draggable turntable preview and export
**GLB / OBJ / STL / PLY**. Edit a number in the program, press *Build*, get a variant.

```
 your text / image ──► Wajeeha ──► LM Studio (Dust GGUF) ──► Sand3D program
                                                          │
        GLB / OBJ / STL / PLY  ◄──  bpy + Sand3D (Python 3.13, CPU)  ◄─┘
```

Everything is CPU-based - no CUDA anywhere. Dust builds hard-surface objects, plants / rocks /
terrain and CAD parts. It does **not** build creatures, animals or people.

---

## 1. What you need

| Requirement | Why |
|---|---|
| **Windows 10/11 (64-bit)** | target platform of the .bat scripts / .exe |
| **LM Studio** | runs the Dust GGUF model and exposes a local server |
| **Python 3.13 (64-bit)** | runs the generated Sand3D programs (`bpy 5.2.5` ships wheels for 3.13 only) ; I tested on 3.13.9 |
| ~1.6 GB (2B) / more for 4B, 9B | the Q4_K_M model file |
| ~0.5 GB | `bpy` + Sand3D download |

Get Python 3.13 from <https://www.python.org/downloads/> and **tick "Add python.exe to PATH"**
(not required - you can also point the app at it manually, see below).

**Note:** I tried 3.13.0 before. But it has tkinter,tcl issues. So that is why it is requested to test an upper 3.13 verion like 3.13.9.

---

## Application Screenshots
Explore the application through the screenshots below.

<table>
<tr>
<td align="center" width="33%">
<img src="Screenshots/Screenshot%20(1).png" width="100%" alt="Screenshot 1"/>
<br/>
<b>Screenshot 1</b>
</td>
<td align="center" width="33%">
<img src="Screenshots/Screenshot%20(2).png" width="100%" alt="Screenshot 2"/>
<br/>
<b>Screenshot 2</b>
</td>
<td align="center" width="33%">
<img src="Screenshots/Screenshot%20(3).png" width="100%" alt="Screenshot 3"/>
<br/>
<b>Screenshot 3</b>
</td>
</tr>
<tr>
<td align="center">
<img src="Screenshots/Screenshot%20(4).png" width="100%" alt="Screenshot 4"/>
<br/>
<b>Screenshot 4</b>
</td>
<td align="center">
<img src="Screenshots/Screenshot%20(5).png" width="100%" alt="Screenshot 5"/>
<br/>
<b>Screenshot 5</b>
</td>
<td align="center">
<img src="Screenshots/Screenshot%20(6).png" width="100%" alt="Screenshot 6"/>
<br/>
<b>Screenshot 6</b>
</td>
</tr>
<tr>
<td align="center">
<img src="Screenshots/Screenshot%20(7).png" width="100%" alt="Screenshot 7"/>
<br/>
<b>Screenshot 7</b>
</td>
<td align="center">
<img src="Screenshots/Screenshot%20(8).png" width="100%" alt="Screenshot 8"/>
<br/>
<b>Screenshot 8</b>
</td>
<td align="center">
<img src="Screenshots/Screenshot%20(9).png" width="100%" alt="Screenshot 9"/>
<br/>
<b>Screenshot 9</b>
</td>
</tr>
<tr>
<td align="center">
<img src="Screenshots/Screenshot%20(10).png" width="100%" alt="Screenshot 10"/>
<br/>
<b>Screenshot 10</b>
</td>
</tr>
</table>

---

## 2. Install

1. Unzip this folder anywhere.
2. Double-click **`install.bat`**. It
   - finds Python 3.13 (PATH → `py` launcher → asks you for a path),
   - creates `.venv` and installs the app requirements,
   - offers to install the **3D runtime** (`bpy` + Sand3D) into a private environment at
     `%APPDATA%\Wajeeha3D\runtime\venv`.
3. Start the app with **`run.bat`**.

> You can skip the runtime question in `install.bat` and do it later from
> *Settings → Python & 3D runtime → Install / repair 3D runtime*.

## 3. Set up LM Studio (one time)

1. Download the GGUF - **Q4_K_M** is the recommended size/quality balance:
   <https://huggingface.co/mradermacher/dust-research-v1-2b-GGUF> (2B, ≈1.6 GB).
   Search for `dust-research-v1-4b` / `-9b` GGUFs the same way if you want the larger models.
   The `mmproj` files are only for image input - **not needed for text prompts**.
2. In LM Studio load the model. For a pure CPU setup set **GPU Offload = 0**.
3. Set the **context length to 16384** or more (programs can be long).
4. Open the **Developer** tab → **Start Server** (default `http://localhost:1234`).
5. Optional: enable *Just-in-Time model loading* so switching 2B/4B/9B in Wajeeha loads the model for you.

## 4. Using Wajeeha

Pick the **Input** at the top of the Studio: **Text** *or* **Image** (one at a time - Dust takes either a description or pictures, not both).

**Studio**

1. Fill in **What is it?** (one sentence) and **What does it look like?** (shapes, parts, proportions).
   Example from the model card: *"An electric guitar for playing amplified music."* /
   *"A thin, rounded double-cutaway body with two pointed horns supports a long narrow neck…"*
   Or click an example chip / **🎲 Surprise me**.
2. Pick the **Dust model** (2B / 4B / 9B), the **output style** (*Parts* for normal objects,
   *Flat* for a single CAD-style solid), whether to declare **moving joints**, and optionally a target
   size (largest side, or a W×D×H bounding box in mm).
3. **Generate.** You'll see the code stream in live, then the model is built and a turntable
   preview appears - drag to rotate, double-click to pause.
4. **Export** GLB / OBJ / STL / PLY from the buttons under the preview.
5. In the **Sand3D program** tab you can edit the code (e.g. change `800` to `1200`) and press
   **▶ Build this program** to create variants without calling the model again.

**Image input** - choose the kind of image(s), add 1-4 pictures, press Generate:

| Image type | Images | Tip |
|---|---|---|
| One photo | 1 | one object, whole in frame, clean background |
| Photos around the object | 1-4 | like a turntable, any lighting, no angles to declare |
| Reference sheet / concept art | 1 | several views on one image, longest side ~768 px; labels / dimension lines are OK |
| Four views of a mesh | 1-4 | square 512×512 views on a plain light background, **in order A-D** (A 45°/+35.26°, B 225°/+35.26°, C 135°/-35.26°, D 315°/-35.26°; azimuth from +x toward +y, z up); four views work best |
| CAD part - four views | 4 | same A-D views; switches the output style to *Flat* (one CAD-style solid) |

Wajeeha prepares the pictures exactly as the model card asks (transparency flattened on white, size ≤ 512×512 pixels in
area, sides multiples of 32) and saves the prepared copies in the model's library folder. Add them in the order you want;
click a thumbnail to replace it, ✕ to remove it.

**Image input needs a vision-enabled model in LM Studio:** download `mmproj-Q8_0.gguf` (0.5 GB, or `mmproj-f16.gguf`) from
the same GGUF page and put it in the **same folder as the model's `.gguf`**. Reload the model - it should now show the vision
(eye) badge. Images always use LM Studio's chat endpoint (the *raw* prompt mode only applies to text).

**Library** - every generation is saved (program, models, preview frames) in
`Documents\Wajeeha3D\<date>_<name>\` and can be re-opened any time.

**Settings**

| Section | What it does |
|---|---|
| LM Studio connection | server URL, API key, *Test connection*, prompt mode (`chat`, or `raw` = exact ChatML from the model card) |
| Dust models | choose the active size and the exact LM Studio model name for **2B, 4B and 9B** (dropdown is filled from LM Studio) |
| Generation | temperature (0 = greedy, as benchmarked), max tokens, header version |
| Python & 3D runtime | auto-detects Python, lets you pick another one or set a **custom path**, installs / checks `bpy` + Sand3D |
| Preview & export | Workbench / Cycles-CPU preview, frames, resolution, extra export formats, build timeout |
| Output & appearance | output folder, dark / light theme |

The sidebar shows live status lights for **LM Studio**, **Python 3.13** and the **3D runtime**.

## 5. How Python is found (important for the .exe)

The compiled `.exe` contains the GUI only. Running Sand3D needs a real Python 3.13 with `bpy`, so
at start-up Wajeeha looks for Python in this order:

1. the **custom path** you typed in Settings (a `python.exe` or the folder containing it),
2. every folder in your **`PATH` environment variable**,
3. the Windows **`py` launcher** (`py -0p`),
4. typical install folders (`%LOCALAPPDATA%\Programs\Python\Python313`, `C:\Python313`, `Program Files`).

Each candidate is actually executed to read its version. Anything that isn't 3.13 64-bit is flagged.
If nothing is found you get a clear message and can browse to `python.exe` manually. Once a good
Python is selected, **Install / repair 3D runtime** creates a private venv and installs
`bpy==5.2.5` and Sand3D 1.7.0 (downloaded as a zip from GitHub - Git is *not* required).

## 6. Build a standalone .exe

```bat
install.bat
build.bat            :: folder build  ->  dist\Wajeeha3D\Wajeeha3D.exe   (recommended, starts fast)
build.bat onefile    :: single file   ->  dist\Wajeeha3D.exe             (slower start-up)
```

Copy the `dist\Wajeeha3D` folder to any PC. That PC needs LM Studio and Python 3.13 (the app can
install `bpy` + Sand3D for itself). Settings are stored in `%APPDATA%\Wajeeha3D\config.json`.

PyInstaller executables are sometimes flagged by antivirus heuristics - if so, whitelist the
folder or run from source with `run.bat`.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| "No module named 'tkinter'" (exe or run.bat closes immediately) | Your Python was installed without tcl/tk. Settings → Apps → Python 3.13 → Modify → Modify → tick **tcl/tk and IDLE**; delete the `.venv` folder, then run `install.bat` and `build.bat` again |
| LM Studio light is red / "Can't reach LM Studio" | Developer tab → Start Server; check URL/port in Settings; click the LM Studio status light to retry |
| "could not find / load the model" | Copy the exact name from the dropdown in *Settings → Dust models*; load the model in LM Studio or enable JIT loading |
| Code is cut off / syntax error at the end | Raise *Max tokens* and LM Studio's context length (≥ 16384) |
| "cannot take images" / image request fails | Put `mmproj-Q8_0.gguf` next to the model's `.gguf` in LM Studio's model folder, reload the model until it has the vision badge |
| Output looks like chat text instead of code | Try *Prompt mode → raw* in Settings; make sure the loaded model really is a Dust model |
| "Python 3.13 not found" / `python` opens the Microsoft Store | Install Python 3.13 from python.org, or set the custom path. Disable the Store "App execution alias" for python.exe if it hijacks the command |
| Runtime install fails | Check internet/proxy access to pypi.org and github.com; the log in Settings shows the pip error; retry |
| Preview is blank / app says "fast preview unavailable" | Set *Preview engine* to **Cycles (CPU)** - needs no graphics driver |
| Generation is slow | Normal on CPU. Use the 2B model, Q4_K_M, and close other heavy apps |
| Crash on start (exe) | See `%APPDATA%\Wajeeha3D\crash.log` |

## 8. Notes

- **Safety:** the model's output is *code that gets executed*. Wajeeha runs it in a separate
  Python process with a timeout, but this is not a hardened sandbox - don't build programs you
  don't trust, and review code you paste into the editor.
- **License:** the Dust model weights are **CC BY-NC 4.0 (non-commercial)**; the base model
  Qwen3.5-2B is Apache 2.0. Check Sandflow's terms before commercial use. Sand3D and `bpy` have
  their own licenses.
- **Credits:** Dust by Sandflow (<https://arxiv.org/abs/2612.20963>), GGUF quants by mradermacher,
  Sand3D <https://github.com/Sandflow-ai/sand3d>.
- 
## 9. Project layout

```
main.py                 entry point
wajeeha/
  config.py             settings + pinned versions (bpy 5.2.5, Sand3D 1.7.0)
  prompts.py            exact header / ChatML prompt format from the model card
  lmstudio.py           streaming client for LM Studio's local API
  pythonenv.py          Python discovery, private venv, runtime installer
  runtime.py            runs programs in the external Python, streams progress
  runner.py             executed BY the external Python: build, export, CPU preview
  library.py            saved generations
  gui/                  CustomTkinter interface (studio, library, settings, viewer)
install.bat  run.bat  build.bat   Windows scripts
tools/make_icon.py      regenerates assets/logo.png + icon.ico
```

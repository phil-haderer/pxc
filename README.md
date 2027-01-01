<div align="center">

<h1><img src="readme-images/logo.png" alt="PxC" width="418"></h1>

**Version 1.4.1**

[![License: MIT or Apache-2.0](https://img.shields.io/badge/license-MIT%20%7C%20Apache--2.0-blue)](#license)
[![Platform: Windows, Linux Mint and macOS (beta)](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20Mint%20%7C%20macOS%20%28beta%29-lightgrey)](docs/install-windows.md)
[![Python 3.10 or newer](https://img.shields.io/badge/python-3.10%2B-blue)](docs/install-windows.md)

**A companion app that brings Photoshop-style generative AI to PhotoCraft, running on your own PC.**
Pick a function, type a prompt, press Generate: the result arrives as a new layer in your document.

Ideogram 4.6 · Qwen Image 2.1 · Flux 3 Klein · MiniMax H3 Image · MOSS Image · Krea 2 · Z-Image and more

Tested: Windows 11 · macOS (VM) · Linux Mint · PhotoCraft 0.25.0 and 0.23.1 · ComfyUI 0.48.0 and 0.50.0

<img src="readme-images/plugin-window.webp" alt="The PxC window on PhotoCraft: Layout to Image with MOSS Image, two sparrows in golden party hats on a twig, fireworks in the night sky" width="900">

**See PxC in action (2 minutes):**

https://github.com/user-attachments/assets/695cc59e-d3f5-4f4c-b2ea-07398544c1e8

[Watch it in high resolution on YouTube](https://youtu.be/1g94Zmikv8I)

[Coming next](#coming-next) · [New in 1.4.1](#new-in-141) · [Examples](#examples) · [Features](#features) · [Usage Tips](docs/usage-tips.md) · [Before you start](#before-you-start) · [Install on Windows](docs/install-windows.md) · [Install on Linux](docs/install-linux.md) · [Install on macOS](docs/install-macos.md) · [Update](docs/update.md) · [Model downloads](docs/model-downloads.md) · [Help](docs/help.md) · [Manual install](docs/manual-install.md)

</div>

Many test rounds went into PxC, written with the help of Claude Code. Coming from graphic design, I built it for real work: it is already in professional use as a local stand-in for Photoshop's generative functions. Bug reports and ideas go straight into the next versions.

## Coming next

- **Harmonize for more models:** it will also work with Ideogram 4.6 and MiniMax H3 Image.
- **Better masks and more options for Harmonize:** PxC keeps your original background around the object and its shadow.
- **ComfyUI with a password:** you can add a user name and password to the ComfyUI address.
- **The queue as your history:** double-click a finished run to load its settings again.

## New in 1.4.1

- ★ **Harmonize** (Qwen Image 2.1, Flux 2): paste a cut-out person or object on top of your picture, and PxC matches its light, colors and shadow to the picture below. Experimental, will be improved further. [How it works](docs/usage-tips.md#harmonize)
- **Easier to read:** darker input fields, brighter blue texts, and readable file dialogs on Linux with Tk 9.
- **Connection fixes:** PxC starts even when another program uses PhotoCraft's port, and the ComfyUI address may contain a path.
- **Added in 1.4.0:**
  - ★ **Vary Image** (Flux 3, Flux 2, Qwen Image 2.1, Fibo, Krea 2, MiniMax, Z-Image and Ideogram 4.6): one click makes a variation of the open picture, Subtle or Strong, without a prompt if you like. [How it works](docs/usage-tips.md#vary-image)
  - ★ **Kandinsky ImageSR 2.0 is now easy to install:** the model for Upscale and Refine Image needs no prompt (the Creativity slider sets how much new detail it adds) and now runs on ComfyUI's own nodes, without an add-on. It needs ComfyUI 0.50 or newer; PxC downloads its files ([details](docs/model-downloads.md)).
  - ★ **Replace Background** (Ideogram 4.6): describe the new background; PxC cuts your subject out, paints the background and puts both into PhotoCraft as two layers, with an editable mask on the subject. [How it works](docs/usage-tips.md#replace-background)
  - **Ideogram 4.6 does more:**
    - **Upscale** makes small, blurry or compressed pictures sharp again and stays close to the original (needs a [LoRA](https://huggingface.co/Mayradai/ID4.6_Upscale_lora)).
    - **Sketch to image** and **Scribble on photo** are new, and **Remove** works much more reliably: name what to remove.
    - **Resolution slider** under Generate: see before you start whether the result will be sharp or soft, and move the slider right for more detail.
  - **Better Remove with Qwen Image 2.1:** with an optional remove LoRA (it needs the Turbo LoRA), Remove runs in 8 steps and removes more cleanly.
  - **Upscale and Refine Image:** the **Mix Source/New** slider now sits in the main window with Kandinsky ImageSR and Flux 3: pull it lower when wrinkles or details look too hard.
  - **True colors:** photos in Adobe RGB, Display P3 or ProPhoto RGB go to the models with their real colors, and results come back in the photo's own color profile.
  - **Models are more flexible now.** A missing LoRA no longer locks the whole model, only the functions that use it. Want one of them later? Download its file in the settings.
  - **PhotoCraft 0.25** works on Windows again.
  - **Interface scale on Linux and macOS:** text, icons and spacing now keep their proportions at every size.
  - **Smaller things:** right-click a setting to reset it to its default, save and load a layout as a JSON file (Templates ▾ in the Layout window), **Open save folder** in the ⋯ menu.
- **Added in 1.3.6 to 1.3.10:**
  - ★ **Fill Selection, rebuilt:** Change only the selected part of the picture. Improved since 1.3.3. Now for Ideogram 4.6, MiniMax H3 Image, Qwen Image 2.1, Flux 2, Flux 3 and Fibo 2.0. A reference image works with all of them except Fibo 2.0. [How it works](docs/usage-tips.md#fill-selection)
    - "Add something new" with an empty prompt is PxC's Generative Fill, as in Photoshop: the selection blends into its surroundings. With a prompt, "Add something new" puts a new object into your selection (optionally with a reference image).
    - "Edit what's there" changes what is already in the picture: change the style or color of an object, or replace clothes with the help of a reference image. Select a jacket, add a reference picture and have it replaced.
    - MiniMax H3 Image can now fill selections too!
  - **Layout to Image:** "Load canvas as background" puts your picture behind the boxes, so you can draw them where things are.
  - **Also new:** Save every image automatically now has one tick per function, custom LoRAs have no limit per model and can be switched off.
  - **Prompt Templates in Fill Selection:** ready sentences for typical edits, with and without a reference image.
  - **MiniMax H3 Image:** "Enhance my Prompt with LLM" is back in Text to Image and Edit image.
  - **Models in all your ComfyUI folders:** PxC also finds models in the folders of an `extra_model_paths.yaml`, and there is a [list of every model file with its folder](docs/models-map.md).
  - **Choose a variant:** click the shown variant again to see your picture as it was before the run. On macOS the window to choose now opens too.
  - **Draw layout:** drag the corner to make the window any size.
  - **Sharper icons** at every display scaling, and on Linux the window has no title bar of its own.

Bug fixes and all older versions: [Changelog](CHANGELOG.md).

<!-- examples:start -->
<a id="examples"></a>

## Examples

**[Which model offers which function](docs/usage-tips.md#which-model-offers-which-function)**

<table>
<tr>
<td width="50%" valign="top"><b>Harmonize</b><br><a href="readme-images/examples/harmonize-chair.jpg"><img src="readme-images/examples/harmonize-chair.jpg" width="100%"></a><br><small>Flux 2 Klein</small></td>
<td width="50%" valign="top"><b>Harmonize</b><br><a href="readme-images/examples/harmonize-old-woman.jpg"><img src="readme-images/examples/harmonize-old-woman.jpg" width="100%"></a><br><small>Qwen Image 2.1</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Harmonize</b><br><a href="readme-images/examples/harmonize-woman.jpg"><img src="readme-images/examples/harmonize-woman.jpg" width="100%"></a><br><small>Qwen Image 2.1</small></td>
<td width="50%" valign="top"><b>Harmonize</b><br><a href="readme-images/examples/harmonize-dog.jpg"><img src="readme-images/examples/harmonize-dog.jpg" width="100%"></a><br><small>Qwen Image 2.1</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Replace Background</b><br><a href="readme-images/examples/replace-background-fox.jpg"><img src="readme-images/examples/replace-background-fox.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a snowy winter forest”</small></td>
<td width="50%" valign="top"><b>Replace Background</b><br><a href="readme-images/examples/replace-background-dogs.jpg"><img src="readme-images/examples/replace-background-dogs.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a forest path covered with autumn leaves”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Replace Background</b><br><a href="readme-images/examples/replace-background-portrait.jpg"><img src="readme-images/examples/replace-background-portrait.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a quiet library with tall wooden bookshelves in warm light”</small></td>
<td width="50%" valign="top"><b>Replace Background</b><br><a href="readme-images/examples/replace-background-kitten.jpg"><img src="readme-images/examples/replace-background-kitten.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a sunny meadow with wild flowers”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Replace Background</b><br><a href="readme-images/examples/replace-background-chair.jpg"><img src="readme-images/examples/replace-background-chair.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a bright living room with a wooden floor”</small></td>
<td width="50%" valign="top"><b>Vary Image</b><br><a href="readme-images/examples/vary-image-poster-ideogram46.jpg"><img src="readme-images/examples/vary-image-poster-ideogram46.jpg" width="100%"></a><br><small>Ideogram 4.6 · Strong · the prompt left empty, PxC describes the picture itself</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Vary Image</b><br><a href="readme-images/examples/vary-image-cat-flux3.jpg"><img src="readme-images/examples/vary-image-cat-flux3.jpg" width="100%"></a><br><small>Flux 3 Klein · Strong</small></td>
<td width="50%" valign="top"><b>Vary Image</b><br><a href="readme-images/examples/vary-image-cat-krea2.jpg"><img src="readme-images/examples/vary-image-cat-krea2.jpg" width="100%"></a><br><small>Krea 2 · Strong</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Vary Image</b><br><a href="readme-images/examples/vary-image-fox.jpg"><img src="readme-images/examples/vary-image-fox.jpg" width="100%"></a><br><small>Qwen Image 2.1 · Strong</small></td>
<td width="50%" valign="top"><b>Vary Image</b><br><a href="readme-images/examples/vary-image-fox-fibo.jpg"><img src="readme-images/examples/vary-image-fox-fibo.jpg" width="100%"></a><br><small>Fibo 2.0 Edit Turbo · Strong</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-sleeping-giant.webp"><img src="readme-images/examples/ideogram46-sleeping-giant.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Tilt-shift miniature photograph of a tiny town built on the back of a sleeping giant, golden hour.” · Edit: “Turn it into a thunderstorm at night: dark sky, lightning, all the windows of the town glowing orange.”</small></td>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-underwater-library.webp"><img src="readme-images/examples/ideogram46-underwater-library.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Sunken Victorian library fully underwater, god rays from above, teal and amber, photorealistic.” · Edit: “Redraw it as a hand-drawn pencil sketch on graph paper, same composition.”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-desert-gas-station.webp"><img src="readme-images/examples/ideogram46-desert-gas-station.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Vintage Kodachrome photo of a lonely desert gas station at dusk, 1960s America, warm grain.” · Edit: “Cover everything in thick moss, vines and flowers as if abandoned for a hundred years.”</small></td>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-bauhaus-poster.webp"><img src="readme-images/examples/ideogram46-bauhaus-poster.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Bauhaus exhibition poster, flat geometric shapes, limited palette of red, black, cream, strong grid.” · Edit: “Replace every circle with a realistic human eyeball and keep the text.”</small></td>
</tr>
<tr>
<td colspan="2" valign="top"><b>Fill Selection: one picture, three ways</b><br><a href="readme-images/examples/fill-three-ways.jpg"><img src="readme-images/examples/fill-three-ways.jpg" width="100%"></a><br><small>Add something new, with a reference image: Ideogram 4.6 · “Place the vase with the red poppies from image 2 on the table in image 1.”<br>Edit what's there: Ideogram 4.6 · “Make the tabletop white marble.”<br>Add something new without a prompt: Qwen Image 2.1 · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-trousers.jpg"><img src="readme-images/examples/fill-edit-trousers.jpg" width="100%"></a><br><small>Ideogram 4.6 · “Replace the brown trousers of the skateboarder with the light blue jeans from image 2, keeping his pose”</small></td>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-tshirt.jpg"><img src="readme-images/examples/fill-edit-tshirt.jpg" width="100%"></a><br><small>Flux 3 Klein · “Replace the green T-shirt of the young man in image 1 with the black T-shirt with the white print from image 2, keeping the book and his hand in front of it”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-car-colour.jpg"><img src="readme-images/examples/fill-edit-car-colour.jpg" width="100%"></a><br><small>Ideogram 4.6 · “Paint the car in the blue of the mug in image 2.”</small></td>
<td width="50%" valign="top"><b>Fill Selection without a prompt</b><br><a href="readme-images/examples/fill-empty-alley.jpg"><img src="readme-images/examples/fill-empty-alley.jpg" width="100%"></a><br><small>Ideogram 4.6 · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, Edit what's there</b><br><a href="readme-images/examples/fill-edit-round-table.jpg"><img src="readme-images/examples/fill-edit-round-table.jpg" width="100%"></a><br><small>MiniMax H3 Image · “Make the table round.”</small></td>
<td width="50%" valign="top"><b>Fill Selection without a prompt</b><br><a href="readme-images/examples/fill-empty-crossing-top.jpg"><img src="readme-images/examples/fill-empty-crossing-top.jpg" width="100%"></a><br><small>Fibo 2.0 Edit Turbo · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Layout to Image</b><br><a href="readme-images/examples/layout-to-image-window.png"><img src="readme-images/examples/layout-to-image-window.png" width="100%"></a><br><small>Three boxes in the Layout window of PxC</small></td>
<td width="50%" valign="top"><a href="readme-images/examples/layout-to-image-1.jpg"><img src="readme-images/examples/layout-to-image-1.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a photograph of a medieval landscape with mountains and green pastures, medieval castle and a small town around it.” · Drop the picture on PxC to load its settings and boxes.</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection: two buttons</b><br><a href="readme-images/new-features/fill-selection-1.webp"><img src="readme-images/new-features/fill-selection-1.webp" width="100%"></a><br><small>"Add something new" or "Edit what's there"; with an empty prompt the selection blends into its surroundings.</small></td>
<td width="50%" valign="top"><b>Choose a variant</b><br><a href="readme-images/new-features/fill-selection-2.webp"><img src="readme-images/new-features/fill-selection-2.webp" width="100%"></a><br><small>Fill and Remove make three versions; click one to see it in PhotoCraft, Apply keeps it.</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Cut out</b><br><a href="readme-images/new-features/cut-out.jpg"><img src="readme-images/new-features/cut-out.jpg" width="100%"></a><br><small>SAM 3 selects what you click (it turns blue); Use as selection hands it to Fill or Remove.</small></td>
<td width="50%" valign="top"><b>Sketch to image</b><br><a href="readme-images/examples/sketch-to-image-easel.jpg"><img src="readme-images/examples/sketch-to-image-easel.jpg" width="100%"></a><br><small>Ideogram 4.6 · Style “Realistic photo” · “a woman painting at an easel in a bright studio”</small></td>
</tr>
</table>

<a href="EXAMPLES.md"><img src="readme-images/all-examples.svg" alt="All examples"></a>
<!-- examples:end -->

## Features

- **Supported models:** local only, they run in ComfyUI on your GPU.
  - Ideogram 4.6
  - Qwen Image 2.1
  - Flux 3 Klein
  - Flux 2 Klein
  - Fibo 2.0 Edit Turbo
  - MiniMax H3 Image
  - MOSS Image
  - Ideogram 4
  - Krea 2 Turbo
  - Z-Image Turbo
  - Kandinsky ImageSR 2.0
  - [your own model files](docs/usage-tips.md#your-models) (experimental, some checkpoints may not work): SD 1.5, SDXL, Pony, Illustrious, NoobAI, SD 3.5, Flux 1, Chroma, Anima

  Some of them are for non-commercial use only, for example Ideogram 4.6, Fibo 2.0 and RMBG-3.0 (used by Replace Background): check the licence on the model page before commercial work.

  Not every model offers every function: see [which model offers which function](docs/usage-tips.md#which-model-offers-which-function).
- **Eleven generation modes** (what each does, with tips: [Functions at a glance](docs/usage-tips.md#functions-at-a-glance)):
  - <img src="readme-images/icons/text-to-image.png" alt="" width="20" height="20">&nbsp; [Text to Image](docs/usage-tips.md#text-to-image)
  - <img src="readme-images/icons/layout.png" alt="" width="20" height="20">&nbsp; [Layout to Image](docs/usage-tips.md#layout-to-image): draw boxes where things go
  - <img src="readme-images/icons/expand.png" alt="" width="20" height="20">&nbsp; [Expand Image](docs/usage-tips.md#expand-image)
  - <img src="readme-images/icons/fill.png" alt="" width="20" height="20">&nbsp; [Fill Selection](docs/usage-tips.md#fill-selection): changes only the area you select; [Add something new](docs/usage-tips.md#add-something-new) (also with an empty prompt) or [Edit what's there](docs/usage-tips.md#edit-whats-there), both also with a reference image (not with Fibo)
  - <img src="readme-images/icons/remove.png" alt="" width="20" height="20">&nbsp; [Remove Selection](docs/usage-tips.md#remove-selection)
  - <img src="readme-images/icons/background.png" alt="" width="20" height="20">&nbsp; [Replace Background](docs/usage-tips.md#replace-background): your subject stays, everything behind it is new
  - <img src="readme-images/icons/harmonize.png" alt="" width="20" height="20">&nbsp; [Harmonize](docs/usage-tips.md#harmonize) (experimental): light, colors and shadow of a pasted object match your picture
  - <img src="readme-images/icons/edit.png" alt="" width="20" height="20">&nbsp; [Edit](docs/usage-tips.md#edit), with five modes in a list: [Edit image](docs/usage-tips.md#edit-image) · [Multi image edit](docs/usage-tips.md#multi-image-edit) · [Sketch to image](docs/usage-tips.md#sketch-to-image) · [Scribble on photo](docs/usage-tips.md#scribble-on-photo) · [Scribble with reference](docs/usage-tips.md#scribble-with-reference)
  - <img src="readme-images/icons/refine.png" alt="" width="20" height="20">&nbsp; [Refine Image](docs/usage-tips.md#refine-image)
  - <img src="readme-images/icons/vary.png" alt="" width="20" height="20">&nbsp; [Vary Image](docs/usage-tips.md#vary-image): a new variation of your picture with every click
  - <img src="readme-images/icons/upscale.png" alt="" width="20" height="20">&nbsp; [Upscale](docs/usage-tips.md#upscale)
- **LLMs included:** tick "Enhance my Prompt with LLM" and a text model rewrites your prompt in detail; in the sketch and scribble modes it reads your drawing and writes the full prompt itself (not with Fibo and MiniMax, which run without it; with Ideogram 4.6, Sketch to image does it when you tick it). [More](docs/usage-tips.md#more-features)
- **Variants and choice:** Fill, Remove and Harmonize make three variants; a small window shows them all, one click puts that one in PhotoCraft.
- <img src="readme-images/icons/cut.png" alt="" width="20" height="20">&nbsp;**Cut out** (BiRefNet, RMBG-2.0, RMBG-3.0, SAM 3): four models cut an object free; RMBG-3.0 makes soft masks for hair, glass and smoke, SAM 3 selects what you click. As a selection or a new layer with a mask.
- **Reference images:** drop, paste or add pictures to the reference slots and name them in the prompt with @.
- <img src="readme-images/icons/queue.png" alt="" width="20" height="20">&nbsp;**Queue and batch:** add runs while one is on, or run a whole folder; several PxC installations can share one ComfyUI.
- **Your own prompts and LoRAs:** save any prompt under a name; each model keeps its own custom LoRAs, with trigger words if you use the LoRA Manager.
- **Model files made easy:** **Download missing files** gets each model as one pack, in the right ComfyUI folders (a few files that need a login open in your browser); you can also pick files you already have ([more](docs/usage-tips.md#model-files)).

**[Documentation / Usage Tips](docs/usage-tips.md)**: tips for every mode, which model offers what, all other features and the shortcuts.

## Before you start

You need:

- **Windows 10/11, Linux or macOS (beta)** with a GPU with at least 8 GB VRAM (only tested on NVIDIA).
- **[PhotoCraft](https://github.com/storytold/photocraft/releases) 0.23.1 or newer**: the image editor where you work.
- **[ComfyUI](https://github.com/comfyanonymous/ComfyUI#installing) 0.50 or newer**: runs the AI models; leave it running while you work. (With an older one, Kandinsky ImageSR does not run; Ideogram 4.6 needs at least 0.48, Ideogram 4 and Fibo at least 0.46.)
- **[ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes)**, an add-on (custom node pack) for ComfyUI. Upscale and Layout to Image use it in several models; without it, Flux 2 and Ideogram do not run at all. If you already have ComfyUI, install it from the ComfyUI Manager, then restart ComfyUI. If you are new to ComfyUI, take [ComfyUI Easy Install](https://github.com/Tavris1/ComfyUI-Easy-Install): it already includes KJNodes. “Download missing files” in PxC does not install add-ons.
- **[Python](https://www.python.org/downloads/windows/) 3.10 or newer**. No Python yet? On Windows the setup offers to install it for you, or take the portable ZIP, which brings its own.
- **About 12 to 20 GB of free disk space** for most models; the exact size of each one is in [Model downloads](docs/model-downloads.md). More for MiniMax H3 Image (about 38 GB, or 29 GB with the smaller variant) and Ideogram 4 (about 29 GB). Replace Background needs up to 13 GB extra for RMBG-3.0.

ComfyUI can also run on another computer in your network (Windows, Linux and macOS): start it there with `--listen`, then enter its address in PxC under gear ▸ **Other settings** ▸ **ComfyUI address**.

Then follow [Install on Windows](docs/install-windows.md), [Install on Linux](docs/install-linux.md) or [Install on macOS (beta)](docs/install-macos.md).

**Tip:** install with git (`git clone https://github.com/phil-haderer/pxc.git`, then the setup) and every later update is one button: **Update now** in gear ▸ Other settings.

## More pages

- Install: [Windows](docs/install-windows.md) · [Linux](docs/install-linux.md) · [macOS (beta)](docs/install-macos.md)
- [Update](docs/update.md)
- [Model downloads](docs/model-downloads.md): every file with its size, folder and link
- [Documentation / Usage Tips](docs/usage-tips.md)
- [Style prompt examples](docs/styles.md)
- [Help](docs/help.md) and how to report a problem
- [Manual install and known limitations](docs/manual-install.md)
- [All examples](EXAMPLES.md) and the [Changelog](CHANGELOG.md)

> Unofficial community project, not affiliated with PhotoCraft, ArtCraft or Storyteller. PhotoCraft is in early alpha.

## License

PxC's code is free to use under your choice of [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). The AI models are not
included; each has its own licence on its model page.

## Credits

PxC started as a fork of [photocraft-comfyui-bridge](https://github.com/Peszemeszek/photocraft-comfyui-bridge) by Przemysław Kudaka (Peszemeszek), MIT or Apache-2.0. Parts of its code for the PhotoCraft and ComfyUI connection are still in PxC.

Also uses [ComfyUI](https://github.com/comfyanonymous/ComfyUI), the [Inter](https://rsms.me/inter/) font (SIL OFL 1.1), [Lucide](https://lucide.dev) icons (ISC), style texts from [Krea2-Style-Explorer](https://github.com/ThetaCursed/Krea2-Style-Explorer) by ThetaCursed (MIT) and name matching adapted from ComfyUI Model Linker by kianxyzw (MIT). The box editor of Layout to Image was inspired by the one in [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) by kijai.

Photos: Magnific, Freepik, Pexels, Unsplash, Pixabay

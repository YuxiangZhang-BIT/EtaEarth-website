# EtaEarth project page

Run the following command from this directory to preview the static page.

    python -m http.server 8000 --bind 127.0.0.1

Open `http://127.0.0.1:8000/` in a browser. The page is ready to serve from a static host, including a repository subpath. A host that supports HTTP byte ranges enables seeking before the full video has loaded.

The footer displays total page views through [Hits.sh](https://github.com/silentsoft/hits) on public web hosts. The counter is keyed by the deployed host and page path. Directory URLs and `index.html` share a count.

- `Figures/` contains the original manuscript figures. `assets/` contains optimized previews, an illustrative Earth image, and the finished video.
- The tokenizer, fusion, and prediction panels are cropped from `Figures/EtaEarth.png`. The encoder views use `Figures/motivation.png` and `Figures/encoder.png`. The four sensor previews and `Figures/wavelength-aware-projection.png` use the supplied standalone images.
- `assets/etaearth-method.mp4` is a 75-second silent explainer with English on-screen text. The page also includes captions and a transcript.
- To regenerate the film, install Pillow and imageio-ffmpeg, then run `python tools/render_method.py --font-dir /path/to/montserrat-otf`. The font directory must contain `Montserrat-Bold.otf` and `Montserrat-Medium.otf`.

## Earth illustration

`assets/earth-orbit.webp` supplies the opening background and the method film illustration. It was created with the built-in ImageGen tool using the following prompt.

> Create a premium cinematic wide hero background for the EtaEarth Earth observation research paper website, landscape 3:2. A photorealistic blue planet Earth seen from medium-high orbit with Africa and the Mediterranean, turning into deep shadow. The very large globe is off center to the right, rightmost edge partially out of frame, with its curving northwestern limb rising from the bottom center to the upper right. Leftmost 45 percent is near-black navy negative space with very few stars for web title text. Emphasize realistic sharply resolved satellite terrain, blue-green water, subtle clouds, and a thin luminous cool-cyan atmosphere with barely visible scientific orbital rings crossing the dark beyond the limb. Dark, sophisticated scientific observatory aesthetic, high dynamic range, rich marine navy, muted forest teal, precise physical atmosphere. Make Earth immediately identifiable, detailed but dim enough for fine white interface lines on top. No labels, no words, no glyphs, no logos, no borders, no mockup of website.

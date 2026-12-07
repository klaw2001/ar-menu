# Chaai Chaat Curry: QR menu with "View on your table"

Customers scan a QR code, browse the menu, and tap **View on table** on a dish. Their camera opens and the dish appears at real size on the table. Nothing needs installing:
- **Android** (Chrome) uses Google's built-in AR viewer.
- **iPhone** (Safari) uses Apple's AR Quick Look.

## Files

| Path | What it is |
|---|---|
| `index.html` | The customer menu |
| `menu.json` | All dishes: names, descriptions, prices, photos, 3D files. Edit this to change the menu |
| `qr.html` | Staff page: prints QR table cards and runs a camera test |
| `images/` | Dish photos taken from the menu master deck (`thumbs/` holds the small list versions) |
| `models/` | 3D files. It only has `test-plate.glb/.usdz` (a plain plate for the camera test) for now |
| `vendor/` | Google's model-viewer and a QR-code library, bundled so the site doesn't depend on other servers |

## 1. Put it online

The camera only works over **https**, so the site needs a real web address. Any static host will do:
- **Netlify Drop**: go to app.netlify.com/drop and drag this folder onto the page. You get an https link straight away.
- **GitHub Pages**, **Vercel** or **Cloudflare Pages**: upload the folder as it is. There's no build step.
- **The restaurant's own domain**: upload the folder to `https://yourdomain/menu/`.

Opening `index.html` directly from your computer won't work, because the browser blocks loading `menu.json` that way.

## 2. Print the QR codes

Open `https://<your-site>/qr.html`. The link fills itself in. Enter the number of tables and press **Print cards**. Each card's code opens the menu with that table's number at the top.

On the same page, **Camera test** puts a plain white plate on the table. Try it on an Android phone and on an iPhone before launch.

## 3. Add a dish in 3D

1. Get a realistic 3D model of the dish (see below) and export it as **.glb**, plus **.usdz** if the tool offers it.
2. Name the files after the dish's `id` in `menu.json`, e.g. `models/idli.glb` and `models/idli.usdz`.
3. In `menu.json`, set these on that dish:
   ```json
   "model": "models/idli.glb",
   "iosModel": "models/idli.usdz"
   ```
   The **View on table** button then appears on that dish automatically. If there's no `.usdz`, iPhones convert the `.glb` on the fly. That works, but it's a little slower to open.

Model checklist:
- **Real-world size, in metres.** A 25 cm plate should be 0.25 wide. Customers see the dish at exactly this size.
- **Resting on the ground plane**, centred.
- **Under about 5 MB per file**, so it opens quickly on mobile data.
- **Include the plate or bowl** it's served in, so it looks the way it really arrives.

## Right now

The menu shows one dish, **Sweet Potato Fries**, with its 3D model in `models/sweet-potato-fries.glb` (Android) and `.usdz` (iPhone). The full 112-dish menu is saved in `menu-full.json`. Copy it over `menu.json` to bring every dish back; the fries keep their 3D model only if you copy those two lines across too.

To try the camera on every dish with a plain test plate, add `?demo=1` to the link.

## Preparing a new dish model (tools/)

Raw image-to-3D exports are usually huge, around 2 m wide, and centred instead of resting on the table. The fries came in at 13.8 MB. Two scripts fix that:

```bash
# 1. Real size (here 22 cm wide), resting on the table, fewer triangles, 2048px JPEG texture
npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer sharp
node tools/prep_model.mjs raw.glb models/<dish-id>.glb 0.22
# 2. Compact iPhone version
pip install usd-core trimesh pillow numpy
python3 tools/glb2usdz.py models/<dish-id>.glb models/<dish-id>.usdz
```

The fries ended up at 2.8 MB (.glb) and 2.6 MB (.usdz).

## Getting realistic (not cartoon) models

- **Scan the real dish (most realistic).** Plate the dish the way it's served, put it on a turntable in soft even light, and capture it with a photogrammetry app such as Polycam, RealityScan, KIRI Engine, or any app that uses Apple's Object Capture. Take about 60–100 photos, all the way round, at two or three heights. Export GLB + USDZ.
- **Generate from the existing photos (fastest).** Upload the dish photo from `images/` to an image-to-3D tool such as Tripo, Meshy, Hyper3D Rodin or Hunyuan3D, then export GLB (and USDZ where offered). Check each result on a phone. The back of the dish is guessed, and sauces or garnish sometimes need a retry.

A good plan is to scan the 10–15 best sellers and generate the rest.

## Editing the menu

- **Prices:** the deck had none, so every `price` is `null`, which hides it. Set a number, e.g. `"price": 40`.
- **Descriptions:** written from the ingredient lists in the deck. Reword freely.
- **Spelling fixes made:** "Feezers" → "Freezers", "Hydrabad" → "Hyderabad", "Gujrat" → "Gujarat", "Aaam Panha" → "Aam Panha".
- **Removed:** the deck's second "Mix Veg + Jeera Rice" page (filed under Bread Bowl), which duplicated the Rice Bowl one.
- **Dishes in two sections:** Sabudana Wada, Sabudana Khichdi, Bun Maska, Jam Bun Maska, Sweet Potato Fries and Banana Fries appear in both of their sections in the deck, so they're listed twice here too.

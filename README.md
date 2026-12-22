# my-specifications

Interactive 2D wiring schematic, 3D PC tower internals viewer, and beginner-safe assembly checklist driven directly by [`specs.json`](./specs.json).

Built for the **TUAN** workstation build (**AMD Ryzen 7 9850X3D**, **MSI MAG X870E TOMAHAWK WIFI**, **MSI RTX 5070 Ti GAMING TRIO OC**, **Corsair RM750x SHIFT**, **Thermalright Phantom Spirit 120 SE ARGB**, **Fractal Design North Chalk White TG**).

## Features
- **2D Interactive Wiring Schematic (SVG):** Zoomable/pannable board & component schematic with toggleable layers (*Power*, *Fans & 5V ARGB*, *PCIe & M.2 Storage*, *Case Front I/O*), step filtering, `JFP1` pinout map, and explicit Do-Not-Fry safety callouts.
- **3D Tower Internals View (React Three Fiber):** Dimensionally proportional Fractal North tower showcasing side-mounted **RM750x SHIFT** Type 5 cable routing, exploded-view slider, camera presets, and click-to-inspect component specs.
- **Step-by-Step Build Checklist & Clearances:** 8-step persistent checklist and verified millimeter clearance bars.
- **Toggleable Themes:** Dark technical/blueprint theme and Light clean/minimal theme.

## Local Development

```bash
npm install
npm run dev
```

## Production Build & GitHub Pages

```bash
npm run build
```

Pushing to `main` automatically builds and deploys `dist/` to GitHub Pages via [`.github/workflows/deploy.yml`](./.github/workflows/deploy.yml). Enable **Settings → Pages → Source: GitHub Actions** in the repository settings once merged.

import specsJson from '../../specs.json';

export type WiringLayer = 'power' | 'cooling' | 'data' | 'front-panel';

export type ComponentId =
  | 'cpu'
  | 'motherboard'
  | 'ram'
  | 'gpu'
  | 'ssd'
  | 'ssd2'
  | 'cooler'
  | 'psu'
  | 'case'
  | 'fans'
  | 'rear-fan';

export interface ComponentPricing {
  priceVnd: number;
  originalPriceVnd?: number;
  purchaseDate?: string;
  estimated?: boolean;
  includedWith?: string;
}

export interface HardwareComponent {
  id: ComponentId;
  name: string;
  shortName: string;
  category: string;
  specFromJson: string;
  statusNote?: string;
  dimensionsMm: string;
  powerDraw: string;
  accentColor: string;
  pricing: ComponentPricing;
  keySpecs: { label: string; value: string }[];
  connectors: string[];
  safetyNotes: string[];
  manualUrl: string;
  manualLabel: string;
}

export interface MotherboardHeader {
  id: string;
  label: string;
  x: number; // Position inside 2D motherboard SVG box (0..420)
  y: number; // Position inside 2D motherboard SVG box (0..520)
  w: number;
  h: number;
  layer: WiringLayer | 'warning';
  used: boolean;
  pins: string;
  rating: string;
  connectsTo: string;
  warning?: string;
}

export interface WiringConnection {
  id: string;
  label: string;
  shortLabel: string;
  layer: WiringLayer;
  step: number;
  from: { componentId: ComponentId; port: string };
  to: { componentId: ComponentId; port: string; headerId?: string };
  cableType: string;
  boxCableNumber?: string;
  partNumber?: string;
  voltage: string;
  criticality: 'critical' | 'caution' | 'standard';
  instructions: string;
  doNotDo: string;
  svgPoints: [number, number][];
  points3d: [number, number, number][];
}

export interface AssemblyStep {
  step: number;
  title: string;
  phase: 'Bench Prep' | 'Chassis Install' | 'Power & Wiring' | 'Final Check';
  summary: string;
  checklist: string[];
  safetyTip: string;
  relatedComponents: ComponentId[];
  relatedWireIds: string[];
}

export interface ClearanceCheck {
  label: string;
  installedMm: number;
  maxAllowedMm: number;
  status: 'comfortable' | 'snug';
  note: string;
}

const tuanSpecs = specsJson.PCs.TUAN;
const tuanPricing = specsJson.PCs.TUAN_PRICING;

export const VND_PER_USD = tuanPricing.exchangeRateVndPerUsd;

export function formatVnd(amount: number): string {
  return `${Math.round(amount).toLocaleString('en-US')}₫`;
}

export function formatUsd(vndAmount: number): string {
  const usd = vndAmount / VND_PER_USD;
  return `$${usd.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatPurchaseDate(isoDate?: string): string | null {
  if (!isoDate) return null;
  const parsed = new Date(`${isoDate}T00:00:00`);
  if (Number.isNaN(parsed.getTime())) return isoDate;
  return parsed.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function getDiscountPercent(priceVnd: number, originalPriceVnd?: number): number | null {
  if (!originalPriceVnd || originalPriceVnd <= priceVnd) return null;
  return Math.round(((originalPriceVnd - priceVnd) / originalPriceVnd) * 100);
}

export interface BuildPriceSummary {
  totalPaidVnd: number;
  totalOriginalVnd: number;
  totalSavedVnd: number;
  estimatedCount: number;
}

export function getBuildPriceSummary(): BuildPriceSummary {
  let totalPaidVnd = 0;
  let totalOriginalVnd = 0;
  let estimatedCount = 0;

  for (const comp of Object.values(COMPONENTS)) {
    totalPaidVnd += comp.pricing.priceVnd;
    totalOriginalVnd += comp.pricing.originalPriceVnd ?? comp.pricing.priceVnd;
    if (comp.pricing.estimated) estimatedCount += 1;
  }

  return {
    totalPaidVnd,
    totalOriginalVnd,
    totalSavedVnd: Math.max(0, totalOriginalVnd - totalPaidVnd),
    estimatedCount,
  };
}

export const LAYER_META: Record<
  WiringLayer,
  { label: string; color: string; description: string }
> = {
  power: {
    label: 'Power (PSU)',
    color: '#ef4444',
    description: 'RM750x SHIFT Type 5 modular power rails (ATX, EPS12V, 12V-2x6)',
  },
  cooling: {
    label: 'Fans & 5V ARGB',
    color: '#06b6d4',
    description: '4-pin PWM fan control & 5V 3-pin Addressable RGB',
  },
  data: {
    label: 'PCIe & M.2 Storage',
    color: '#a855f7',
    description: 'Direct-to-CPU PCIe 5.0 x16 graphics & M.2 NVMe slot',
  },
  'front-panel': {
    label: 'Case Front I/O',
    color: '#f59e0b',
    description: 'Fractal North power switch, USB-C, USB 3.0 & HD Audio',
  },
};

export const COMPONENTS: Record<ComponentId, HardwareComponent> = {
  cpu: {
    id: 'cpu',
    name: 'AMD Ryzen 7 9850X3D',
    shortName: 'Ryzen 7 9850X3D',
    category: 'Processor (AM5)',
    specFromJson: tuanSpecs.CPU,
    statusNote: 'OEM/Tray OPN: 100-000001973 • Granite Ridge (Zen 5) 3D V-Cache',
    dimensionsMm: '40 × 40 mm (Socket AM5 LGA1718)',
    powerDraw: '120 W TDP',
    accentColor: '#f97316',
    pricing: tuanPricing.components.CPU,
    keySpecs: [
      { label: 'Socket', value: 'AM5 (LGA1718 — pins are on the motherboard)' },
      { label: 'Architecture', value: 'Granite Ridge (Zen 5) w/ 3D V-Cache' },
      { label: 'Cores / Threads', value: '8 Cores / 16 Threads (SMT)' },
      { label: 'Clock Speed', value: '4.7 GHz Base / Up to 5.6 GHz Boost' },
      { label: 'Cache', value: '104 MB Total (96 MB L3 3D V-Cache + 8 MB L2)' },
      { label: 'Max Temp (Tjmax)', value: '95°C' },
      { label: 'Integrated Graphics', value: 'AMD Radeon Graphics (2 CUs, up to 2200 MHz)' },
      { label: 'PCIe', value: 'PCIe 5.0 (28 total / 24 usable lanes)' },
      { label: 'Memory Support', value: 'Dual-Channel DDR5 (EXPO ready)' },
    ],
    connectors: ['Socket AM5 (zero insertion force — align gold triangle to top-left)'],
    safetyNotes: [
      'Never touch the gold pins inside the motherboard AM5 socket.',
      'Align the gold triangle on the CPU corner with the triangle on the socket frame before lowering.',
      'Keep the black plastic socket cover on until the CPU is seated—it pops off automatically when latching.',
    ],
    manualUrl: 'https://www.amd.com/en/products/processors/desktops/ryzen/9000-series/amd-ryzen-7-9850x3d.html',
    manualLabel: 'AMD Ryzen 7 9850X3D Official Specs',
  },
  motherboard: {
    id: 'motherboard',
    name: 'MSI MAG X870E TOMAHAWK WIFI',
    shortName: 'MAG X870E Tomahawk',
    category: 'Motherboard (ATX)',
    specFromJson: tuanSpecs.Motherboard,
    dimensionsMm: '304.8 × 243.84 mm (Standard ATX)',
    powerDraw: 'ATX 24-pin + Dual 8-pin EPS12V',
    accentColor: '#10b981',
    pricing: tuanPricing.components.Motherboard,
    keySpecs: [
      { label: 'Chipset / Socket', value: 'AMD X870E / AM5 (Ryzen 7000/8000/9000)' },
      { label: 'Memory Slots', value: '4× DDR5 UDIMM (use DIMMA2 & DIMMB2 for 2 sticks)' },
      { label: 'M.2 Slots', value: '4× M.2 (M2_1 direct CPU PCIe 5.0 x4; M2_2 shares with USB4)' },
      { label: 'Fan Headers', value: 'CPU_FAN1 (2A), PUMP_SYS1 (3A), SYS_FAN1–6 (1A each)' },
      { label: 'RGB Headers', value: '3× JARGB_V2 (5V 3-pin) + 1× JRGB1 (12V 4-pin)' },
      { label: 'Diagnostics', value: 'EZ Debug LED + EZ Digi-Debug 2-digit code display' },
    ],
    connectors: [
      'ATX_PWR1 (24-pin)',
      'CPU_PWR1 & CPU_PWR2 (2× 8-pin)',
      'PCIE_PWR1 (8-pin supplemental, bottom edge)',
      'PCI_E1 (Armored PCIe 5.0 x16)',
      'M2_1 (CPU PCIe 5.0 x4)',
      'JUSBC1 (20Gbps Type-C w/ 27W PD), JUSB3~4 (USB 5Gbps), JFP1, JAUD1',
    ],
    safetyNotes: [
      'Verify all 9 ATX standoffs in the Fractal North match the board holes—an extra standoff behind the PCB causes a short circuit.',
      'Use M2_1 for the primary NVMe SSD so you do not trigger PCIe lane sharing with rear USB4 ports (which affects M2_2).',
      'Never plug 5V 3-pin ARGB cables into JRGB1 (12V 4-pin).',
    ],
    manualUrl: 'https://download.msi.com/archive/mnu_exe/mb/MAGX870ETOMAHAWKWIFI_English.pdf',
    manualLabel: 'MSI MAG X870E TOMAHAWK WIFI Manual (PDF)',
  },
  ram: {
    id: 'ram',
    name: 'Corsair Vengeance RGB 32GB (2×16GB) DDR5-6000 CL36',
    shortName: '32GB DDR5-6000',
    category: 'Memory (DDR5)',
    specFromJson: tuanSpecs.RAM,
    statusNote: 'Confirmed 2×16GB (32GB total) installed in DIMMA2 + DIMMB2',
    dimensionsMm: '138 × 45 × 7 mm (per module)',
    powerDraw: '1.35 V (EXPO / XMP)',
    accentColor: '#38bdf8',
    pricing: tuanPricing.components.RAM,
    keySpecs: [
      { label: 'Capacity', value: '32 GB (2 × 16 GB Dual-Channel)' },
      { label: 'Speed / Timing', value: 'DDR5-6000 MT/s CL36 (AMD EXPO)' },
      { label: 'Target Slots', value: 'DIMMA2 (Slot 2) & DIMMB2 (Slot 4)' },
      { label: 'Height', value: '45 mm — front cooler fan sits slightly raised (~9 mm)' },
    ],
    connectors: ['288-pin DDR5 UDIMM (keyed off-center notch)'],
    safetyNotes: [
      'Always populate DIMMA2 & DIMMB2 (2nd and 4th slots from the CPU) first per MSI manual.',
      'Confirm the off-center notch aligns before pressing firmly until the top latch clicks.',
      'First AM5 boot performs DDR5 memory training (can take 30–90 seconds—do not panic or cut power).',
    ],
    manualUrl: 'https://www.corsair.com/ww/en/p/memory/cmh16gx5m1e6000z36/vengeance-rgb-16gb-1x16gb-ddr5-dram-6000mts-cl36-amd-expo-intel-xmp-memory-kit-cmh16gx5m1e6000z36',
    manualLabel: 'Corsair Vengeance RGB DDR5 Specs',
  },
  gpu: {
    id: 'gpu',
    name: 'MSI GeForce RTX 5070 Ti 16G GAMING TRIO OC',
    shortName: 'RTX 5070 Ti Trio',
    category: 'Graphics Card',
    specFromJson: tuanSpecs.GPU,
    dimensionsMm: '338 × 140 × 50 mm (2.5-slot, 1296 g)',
    powerDraw: '300 W TDP (16-pin 12V-2x6)',
    accentColor: '#84cc16',
    pricing: tuanPricing.components.GPU,
    keySpecs: [
      { label: 'Model / SKU', value: 'G507T-16GTC (8960 Cores · 16GB GDDR7 28 Gbps 256-bit)' },
      { label: 'Boost Clocks', value: '2580 MHz Extreme (MSI Center) / 2572 MHz GAMING & SILENT' },
      { label: 'Interface', value: 'PCIe 5.0 x16 (install in top armored PCI_E1)' },
      { label: 'Power Input', value: '1× 16-pin 12V-2x6 (use native RM750x SHIFT cable)' },
      { label: 'Display Outputs', value: '3× DisplayPort 2.1b + 1× HDMI 2.1b (up to 4K 480Hz / 8K 120Hz)' },
      { label: 'Recommended PSU', value: '750 W minimum (ATX 3.1 recommended)' },
      { label: 'Length vs Case', value: '338 mm in 355 mm max bay (+17 mm clearance)' },
    ],
    connectors: [
      'PCI_E1 (PCIe 5.0 x16)',
      '1× 12V-2x6 (12+4-pin) from RM750x SHIFT',
      'Dual BIOS Switch (GAMING / SILENT)',
      '3× DisplayPort 2.1b + 1× HDMI 2.1b',
    ],
    safetyNotes: [
      'CRITICAL: Ensure the motherboard EZ PCIe Release button is in the LOCKED position BEFORE inserting the GPU into PCI_E1 (per MSI X870E manual).',
      'CRITICAL: Push the 12V-2x6 connector all the way in until the latch clicks and ZERO gap is visible.',
      'Keep at least 35 mm of straight cable before bending—sharp sideways bends near the plug cause overheating.',
      'Install the MSI anti-sag support bracket included in the GPU box to relieve strain on PCI_E1.',
    ],
    manualUrl: 'https://us.msi.com/Graphics-Card/GeForce-RTX-5070-Ti-16G-GAMING-TRIO-OC/Specification',
    manualLabel: 'MSI RTX 5070 Ti GAMING TRIO OC Specs',
  },
  ssd: {
    id: 'ssd',
    name: 'Samsung 970 EVO Plus 1TB NVMe SSD',
    shortName: '970 EVO Plus 1TB (M2_1)',
    category: 'Primary NVMe Storage',
    specFromJson: tuanSpecs.Storage_M2_1,
    dimensionsMm: '80.15 × 22.15 × 2.38 mm (M.2 2280)',
    powerDraw: '~6 W peak (3.3 V via M.2)',
    accentColor: '#c084fc',
    pricing: tuanPricing.components.Storage_M2_1,
    keySpecs: [
      { label: 'Form Factor', value: 'M.2 2280 (Key M)' },
      { label: 'Interface', value: 'PCIe Gen 3.0 x4 NVMe 1.3' },
      { label: 'Target Slot', value: 'M2_1 (top CPU-linked slot under EZ M.2 Shield Frozr)' },
    ],
    connectors: ['M2_1 (Key M — no PSU cables required)'],
    safetyNotes: [
      'Peel the blue protective plastic film off the motherboard M.2 heatsink thermal pad before reinstalling the heatsink!',
      'Insert at a ~30° angle, press flat, and rotate MSI\'s tool-less EZ M.2 Clip II to lock.',
    ],
    manualUrl: 'https://download.msi.com/archive/mnu_exe/mb/MAGX870ETOMAHAWKWIFI_English.pdf',
    manualLabel: 'MSI M2_1 Installation Guide',
  },
  ssd2: {
    id: 'ssd2',
    name: 'Apacer AS2280P4 256GB NVMe SSD',
    shortName: 'Apacer AS2280P4 (M2_4)',
    category: 'Secondary NVMe Storage',
    specFromJson: tuanSpecs.Storage_M2_4,
    dimensionsMm: '80.0 × 22.0 × 2.25 mm (M.2 2280)',
    powerDraw: '~3.5 W peak (3.3 V via M.2)',
    accentColor: '#a855f7',
    pricing: tuanPricing.components.Storage_M2_4,
    keySpecs: [
      { label: 'Form Factor', value: 'M.2 2280 (Key M)' },
      { label: 'Interface', value: 'PCIe Gen 3.0 x4 NVMe' },
      { label: 'Target Slot', value: 'M2_4 (X870E chipset PCIe 4.0 x4 — zero USB4 lane sharing)' },
    ],
    connectors: ['M2_4 (Key M — no PSU cables required)'],
    safetyNotes: [
      'Install in M2_4 (skipping M2_2) so your rear 40Gbps USB4 ports stay at full speed with zero lane sharing.',
      'Peel the protective plastic film off the lower M.2 heatsink thermal pad before reattaching.',
    ],
    manualUrl: 'https://download.msi.com/archive/mnu_exe/mb/MAGX870ETOMAHAWKWIFI_English.pdf',
    manualLabel: 'MSI M2_4 Installation Guide',
  },
  cooler: {
    id: 'cooler',
    name: 'Thermalright Phantom Spirit 120 SE ARGB',
    shortName: 'Phantom Spirit 120 SE',
    category: 'CPU Air Cooler',
    specFromJson: tuanSpecs.Cooling,
    dimensionsMm: '110 × 125 × 154 mm (Dual-tower, 7 heatpipes)',
    powerDraw: '2× 12V 0.20A PWM + 5V ARGB',
    accentColor: '#06b6d4',
    pricing: tuanPricing.components.Cooling,
    keySpecs: [
      { label: 'Height vs Case', value: '154 mm in 170 mm max clearance (+16 mm margin)' },
      { label: 'Fans', value: '2× TL-C12B-S V2 (120 mm, 4-pin PWM + 3-pin 5V ARGB)' },
      { label: 'Fan Wiring', value: 'Join both fans via included Y-splitter → CPU_FAN1' },
      { label: 'ARGB Wiring', value: 'Daisy-chain 3-pin 5V connectors → JARGB_V2_3 (top-right)' },
    ],
    connectors: ['CPU_FAN1 (4-pin PWM via Y-splitter)', 'JARGB_V2_3 (5V 3-pin ARGB)'],
    safetyNotes: [
      'CRITICAL: Remove the clear plastic peel-off sticker from the copper coldplate before mounting!',
      'CRITICAL: Plug ARGB only into JARGB_V2 (3-pin, 5V)—NEVER into JRGB1 (4-pin, 12V) or the LEDs will burn out.',
      'Orient both fans pushing air toward the rear exhaust (logo facing front, strut grille facing rear).',
      'Because Corsair Vengeance RGB RAM is 45 mm tall, clip the front cooler fan ~9 mm higher on the fin stack.',
    ],
    manualUrl: 'https://www.thermalright.com/product/phantom-spirit-120-se-argb/',
    manualLabel: 'Thermalright Phantom Spirit 120 SE ARGB Specs',
  },
  psu: {
    id: 'psu',
    name: 'Corsair RM750x SHIFT 80+ Gold (CP-9020251-NA)',
    shortName: 'RM750x SHIFT 750W',
    category: 'Power Supply (ATX 3.0/3.1)',
    specFromJson: tuanSpecs.PowerSupply,
    dimensionsMm: '160 × 150 × 86 mm (Side-mounted Type 5 ports)',
    powerDraw: '750 W Continuous (+12V 62.5 A)',
    accentColor: '#ef4444',
    pricing: tuanPricing.components.PowerSupply,
    keySpecs: [
      { label: 'SKU / Model', value: 'CP-9020251-NA / RMN: RPS0159 (75-005190)' },
      { label: 'Cable Standard', value: 'Corsair Type 5 Gen 1 Micro-Fit (side-mounted!)' },
      { label: 'Side Port Layout', value: '1× 18+10-pin ATX, 4× 8-pin PCIe/CPU, 4× 6-pin SATA/PATA' },
      { label: 'Included GPU Cable', value: '1× Native 12V-2x6 (12+4-pin → 2× Type-5 8-pin), 650 mm' },
      { label: 'Included CPU Cables', value: '2× EPS/ATX 12V 8-pin (4+4), 650 mm' },
      { label: 'Included ATX Cable', value: '1× 24-pin ATX (18+10 PSU side), 610 mm' },
      { label: 'Orientation', value: 'Fan facing DOWN (intakes through bottom dust filter)' },
    ],
    connectors: [
      'Side-panel Type 5 ports: 18+10-pin ATX (#1), 4× 8-pin PCIe/CPU (2× #2 EPS + 2× #3 12VHPWR), 1 of 4 top-row 6-pin SATA/PATA (#7 PATA → KENOO rear fan)',
    ],
    safetyNotes: [
      'NEVER mix modular cables from another PSU brand or Corsair Type 4—RMx SHIFT uses Type 5 Micro-Fit exclusively.',
      'CPU (EPS) 8-pin and PCIe 8-pin cables are NOT interchangeable on the component end—check the molded label ("CPU" vs "PCIe").',
      'Fractal North is 215 mm wide (Corsair min 210 mm): pre-plan gentle bends on the right side panel before closing it.',
      'Remove or shift the rear HDD cage forward so the 160 mm PSU sits cleanly with breathing room.',
    ],
    manualUrl: 'https://www.corsair.com/us/en/p/psu/cp-9020251-na/rm750x-shift-80-plus-gold-fully-modular-atx-power-supply-cp-9020251-na',
    manualLabel: 'Corsair RM750x SHIFT Official Specs',
  },
  case: {
    id: 'case',
    name: 'Fractal Design North Chalk White TG Clear (FD-C-NOR1C-04)',
    shortName: 'Fractal North TG',
    category: 'Mid-Tower ATX Case',
    specFromJson: tuanSpecs.Case,
    dimensionsMm: '447 × 215 × 469 mm (L × W × H)',
    powerDraw: 'Front I/O passive',
    accentColor: '#e2e8f0',
    pricing: tuanPricing.components.Case,
    keySpecs: [
      { label: 'GPU Max Length', value: '355 mm with front fans (RTX 5070 Ti = 338 mm)' },
      { label: 'CPU Cooler Max', value: '170 mm (Phantom Spirit = 154 mm)' },
      { label: 'Front I/O', value: '1× USB-C (10/20G), 2× USB 3.0 Type-A, Audio/Mic, Power' },
      { label: 'Included Fans', value: '2× Aspect 14 PWM (140 mm front intake; TG typically omits Mesh fan hub)' },
    ],
    connectors: [
      'USB-C Type-E → JUSBC1',
      'USB 3.0 19-pin → JUSB3',
      'HD Audio → JAUD1',
      'Power SW & Power LED → JFP1',
    ],
    safetyNotes: [
      'Fractal North TG typically does not include the Mesh edition PWM fan hub (check your box just in case); wiring the 2 front fans directly to SYS_FAN1 & SYS_FAN2 always works cleanly.',
      'USB 3.0 19-pin header (JUSB3) has delicate pins—align the plastic notch carefully and insert straight.',
    ],
    manualUrl: 'https://www.adorama.com/col/productManuals/FDCNOR1C04.pdf',
    manualLabel: 'Fractal Design North User Guide (PDF)',
  },
  fans: {
    id: 'fans',
    name: '2× Fractal Aspect 14 PWM (Pre-installed Front Intake)',
    shortName: '2× Aspect 14 PWM',
    category: 'Case Intake Fans',
    specFromJson: 'Included with Fractal Design North Chalk White TG',
    dimensionsMm: '140 × 140 × 25 mm (×2)',
    powerDraw: '~0.20 A each (12V PWM)',
    accentColor: '#14b8a6',
    pricing: {
      priceVnd: 0,
      includedWith: 'Fractal North Chalk White TG',
    },
    keySpecs: [
      { label: 'Mounting', value: 'Pre-installed on front bracket behind oak slats' },
      { label: 'Connector', value: '4-pin PWM with built-in daisy-chain male/female plug' },
      { label: 'Motherboard Target', value: 'SYS_FAN1 & SYS_FAN2 (or daisy-chained to SYS_FAN1)' },
    ],
    connectors: ['4-pin PWM → SYS_FAN1 / SYS_FAN2'],
    safetyNotes: [
      'MSI SYS_FAN1~6 headers are rated 1 A / 12 W each—safe for either individual headers or daisy-chaining both Aspect 14 fans (~0.4 A total).',
      'Keep fan cables routed behind the front grommet so they cannot touch the RTX 5070 Ti fans.',
    ],
    manualUrl: 'https://www.adorama.com/col/productManuals/FDCNOR1C04.pdf',
    manualLabel: 'Fractal North Fan Routing',
  },
  'rear-fan': {
    id: 'rear-fan',
    name: 'KENOO 120mm Rear Exhaust Fan (Temporary Reuse)',
    shortName: 'KENOO 120mm Rear',
    category: 'Case Rear Exhaust Fan (Temp)',
    specFromJson: 'Reused standalone 120mm Molex fan from KENOO ESPORT MCK 100',
    statusNote:
      'Temporary reuse (3D uses scaled 120mm Fractal Aspect placeholder) • Powered by PSU Box #7 PATA (4-pin Molex) at fixed 100% speed',
    dimensionsMm: '120 × 120 × 25 mm',
    powerDraw: '~0.20 A (12V Fixed Molex)',
    accentColor: '#f59e0b',
    pricing: {
      priceVnd: 0,
      includedWith: 'Reused from KENOO ESPORT MCK 100',
    },
    keySpecs: [
      { label: 'Mounting', value: 'Fractal North rear 120mm exhaust grille (behind CPU cooler)' },
      { label: 'Airflow Direction', value: 'Exhaust (Interior → Rear Mesh; open blade face inward, X-struts outward)' },
      { label: 'Connector', value: '4-pin Molex (PATA) — direct to RM750x SHIFT Box #7 PATA cable' },
      { label: 'Speed Control', value: 'Fixed 100% RPM (no PWM / BIOS fan curve)' },
    ],
    connectors: ['4-pin Molex (PATA) → RM750x SHIFT Top Row SATA/PATA 6-pin (Box #7)'],
    safetyNotes: [
      'Uses 1 of 4 top-row 6-pin SATA/PATA sockets on the RM750x SHIFT—does not take any 8-pin CPU/GPU ports.',
      'Optional: unplug Box #7 PATA and remove this fan anytime if you prefer quieter PWM-only cooling or upgrade to a 120mm PWM exhaust fan on SYS_FAN.',
    ],
    manualUrl: 'https://www.adorama.com/col/productManuals/FDCNOR1C04.pdf',
    manualLabel: 'Fractal North Rear Exhaust Mount',
  },
};

export const MOBO_HEADERS: MotherboardHeader[] = [
  // === TOP EDGE (Left -> Right) ===
  {
    id: 'CPU_PWR2',
    label: 'CPU_PWR2',
    x: 44,
    y: 6,
    w: 50,
    h: 18,
    layer: 'power',
    used: true,
    pins: '8-pin EPS12V (12V)',
    rating: 'Secondary CPU power',
    connectsTo: 'RM750x SHIFT → EPS 8-pin Cable #2',
    warning: 'Your RM750x SHIFT includes 2 EPS cables—connect both for rock-solid VRM delivery.',
  },
  {
    id: 'CPU_PWR1',
    label: 'CPU_PWR1',
    x: 98,
    y: 6,
    w: 50,
    h: 18,
    layer: 'power',
    used: true,
    pins: '8-pin EPS12V (12V)',
    rating: 'Primary CPU power',
    connectsTo: 'RM750x SHIFT → EPS 8-pin Cable #1',
    warning: 'Use cable labeled "CPU" (4+4 pin). Never force a PCIe 6+2 cable here.',
  },
  {
    id: 'CPU_FAN1',
    label: 'CPU_FAN1',
    x: 250,
    y: 6,
    w: 46,
    h: 18,
    layer: 'cooling',
    used: true,
    pins: '4-pin PWM',
    rating: '2A / 24W Auto',
    connectsTo: 'Phantom Spirit 120 SE dual fans (via Y-splitter)',
  },
  {
    id: 'PUMP_SYS1',
    label: 'PUMP',
    x: 299,
    y: 6,
    w: 34,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM (White)',
    rating: '3A / 36W Pump/Fan',
    connectsTo: 'Unused (available for AIO pump or extra fan)',
  },
  {
    id: 'SYS_FAN1',
    label: 'FAN1',
    x: 336,
    y: 6,
    w: 34,
    h: 18,
    layer: 'cooling',
    used: true,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Fractal North 2× Aspect 14 Front Fans (daisy-chained)',
  },
  // === RIGHT EDGE (Top -> Bottom) ===
  {
    id: 'SYS_FAN6',
    label: 'FAN6',
    x: 374,
    y: 24,
    w: 24,
    h: 28,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Unused spare upper-right chassis fan header',
  },
  {
    id: 'JARGB_V2_3',
    label: 'ARGB3',
    x: 374,
    y: 55,
    w: 24,
    h: 30,
    layer: 'cooling',
    used: true,
    pins: '3-pin (5V-D-_-G, White)',
    rating: '5V Addressable RGB',
    connectsTo: 'Phantom Spirit 120 SE ARGB daisy-chain',
    warning: '5V ONLY! Match the missing-pin gap on the 3-pin plug.',
  },
  {
    id: 'ATX_PWR1',
    label: 'ATX_PWR1',
    x: 374,
    y: 112,
    w: 24,
    h: 86,
    layer: 'power',
    used: true,
    pins: '24-pin ATX',
    rating: 'Mainboard Power',
    connectsTo: 'RM750x SHIFT → 24-pin ATX Cable (610mm)',
    warning: 'Support behind the PCB while pushing firmly until the side clip latches.',
  },
  {
    id: 'JAF_2',
    label: 'JAF_2',
    x: 374,
    y: 202,
    w: 24,
    h: 28,
    layer: 'cooling',
    used: false,
    pins: '11-pin MSI EZ Conn V2',
    rating: 'Fan + ARGB + USB 2.0',
    connectsTo: 'Unused (optional MSI EZ Conn cable)',
  },
  // 5 right-angled sockets below JAF_2 (exact physical count from MS-7E59 VER:2.2 PCB)
  {
    id: 'JUSBC1',
    label: 'JUSBC1',
    x: 374,
    y: 236,
    w: 24,
    h: 36,
    layer: 'front-panel',
    used: true,
    pins: '90° Key-A Type-E',
    rating: 'USB 20Gbps (27W PD)',
    connectsTo: 'Fractal North front USB-C cable (right-angle)',
  },
  {
    id: 'SATA1_2',
    label: 'SATA1/2',
    x: 374,
    y: 276,
    w: 24,
    h: 42,
    layer: 'data',
    used: false,
    pins: '2× 90° SATA 6Gbps (Stacked)',
    rating: 'SATA Ports 1 & 2',
    connectsTo: 'Unused (all storage is NVMe M.2)',
  },
  {
    id: 'SATA3_4',
    label: 'SATA3/4',
    x: 374,
    y: 322,
    w: 24,
    h: 42,
    layer: 'data',
    used: false,
    pins: '2× 90° SATA 6Gbps (Stacked)',
    rating: 'SATA Ports 3 & 4',
    connectsTo: 'Unused (all storage is NVMe M.2)',
  },
  {
    id: 'JUSB3',
    label: 'JUSB3',
    x: 374,
    y: 368,
    w: 24,
    h: 44,
    layer: 'front-panel',
    used: true,
    pins: '90° 19-pin USB 5Gbps',
    rating: 'Front USB 3.0 ×2',
    connectsTo: 'Fractal North front USB 3.0 cable (right-angle)',
    warning: 'Delicate pins—align key notch (top) and push straight in without wiggling.',
  },
  {
    id: 'JUSB4',
    label: 'JUSB4',
    x: 374,
    y: 416,
    w: 24,
    h: 44,
    layer: 'front-panel',
    used: false,
    pins: '90° 19-pin USB 5Gbps',
    rating: 'Secondary USB 3.0',
    connectsTo: 'Unused spare right-angle USB 3.0 header',
  },
  // === BOTTOM EDGE — UPPER MICRO-ROW (sits right above bottom row on real PCB) ===
  {
    id: 'JCI1',
    label: 'JCI1',
    x: 102,
    y: 468,
    w: 22,
    h: 13,
    layer: 'front-panel',
    used: false,
    pins: '2-pin Chassis Intrusion',
    rating: 'Chassis Intrusion Sensor',
    connectsTo: 'Unused (sits above JDP1)',
  },
  {
    id: 'JFP2',
    label: 'JFP2',
    x: 302,
    y: 468,
    w: 22,
    h: 13,
    layer: 'front-panel',
    used: false,
    pins: '4-pin Buzzer / Speaker',
    rating: 'Case Buzzer Header',
    connectsTo: 'Unused (sits above SYS_FAN5)',
  },
  {
    id: 'JBAT1',
    label: 'JBAT1',
    x: 326,
    y: 468,
    w: 24,
    h: 13,
    layer: 'front-panel',
    used: false,
    pins: '2-pin Clear CMOS Jumper',
    rating: 'BIOS Reset Jumper',
    connectsTo: 'Unused (sits above JARGB_V2_2)',
  },
  // === BOTTOM EDGE — MAIN ROW (Left -> Right, exact MS-7E59 VER:2.2 order) ===
  {
    id: 'JAUD1',
    label: 'JAUD1',
    x: 6,
    y: 484,
    w: 32,
    h: 18,
    layer: 'front-panel',
    used: true,
    pins: '9-pin HD Audio',
    rating: 'Front Mic / Headphone',
    connectsTo: 'Fractal North HD AUDIO cable',
  },
  {
    id: 'JRGB1',
    label: 'JRGB1',
    x: 40,
    y: 484,
    w: 30,
    h: 18,
    layer: 'warning',
    used: false,
    pins: '4-pin 12V RGB',
    rating: '12V — DO NOT USE',
    connectsTo: 'LEAVE EMPTY for this build',
    warning: 'DANGER: 12V header! Plugging 5V ARGB fans here will fry the LEDs.',
  },
  {
    id: 'JARGB_V2_1',
    label: 'ARGB1',
    x: 72,
    y: 484,
    w: 28,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '3-pin 5V ARGB (White)',
    rating: '5V Addressable RGB',
    connectsTo: 'Unused spare bottom 5V ARGB header',
  },
  {
    id: 'JDP1',
    label: 'JDP1',
    x: 102,
    y: 484,
    w: 22,
    h: 18,
    layer: 'front-panel',
    used: false,
    pins: '4-pin MSI Debug/Factory',
    rating: 'Factory Diagnostic',
    connectsTo: 'Unused (below JCI1)',
  },
  {
    id: 'SYS_FAN2',
    label: 'FAN2',
    x: 126,
    y: 484,
    w: 24,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Unused (both front fans daisy-chained to SYS_FAN1)',
  },
  {
    id: 'PCIE_PWR1',
    label: 'PCIE_PWR',
    x: 152,
    y: 484,
    w: 40,
    h: 18,
    layer: 'power',
    used: false,
    pins: '8-pin PCIe 12V (Gray)',
    rating: 'Optional (+252W PCIe)',
    connectsTo: 'LEAVE EMPTY on RM750x SHIFT (4/4 8-pin PSU ports used by 2× CPU + 2× 12V-2x6)',
    warning: 'Optional for a single GPU (MSI FAQ-10875). Your RM750x SHIFT only has 4× 8-pin PCIe/CPU sockets, which are fully occupied by 2× CPU EPS + 2× 12V-2x6.',
  },
  {
    id: 'JDD1',
    label: 'JDD1',
    x: 194,
    y: 484,
    w: 22,
    h: 18,
    layer: 'front-panel',
    used: false,
    pins: 'Diagnostic Header',
    rating: 'Factory Diagnostic',
    connectsTo: 'Unused (right of PCIE_PWR1)',
  },
  {
    id: 'JUSB1',
    label: 'JUSB1',
    x: 218,
    y: 484,
    w: 24,
    h: 18,
    layer: 'front-panel',
    used: false,
    pins: '9-pin USB 2.0',
    rating: 'Internal USB 2.0',
    connectsTo: 'Unused spare USB 2.0 header',
  },
  {
    id: 'JUSB2',
    label: 'JUSB2',
    x: 244,
    y: 484,
    w: 24,
    h: 18,
    layer: 'front-panel',
    used: false,
    pins: '9-pin USB 2.0',
    rating: 'Internal USB 2.0',
    connectsTo: 'Unused spare USB 2.0 header',
  },
  {
    id: 'SYS_FAN3',
    label: 'F3',
    x: 270,
    y: 484,
    w: 16,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Unused spare chassis fan header (SYS_FAN3)',
  },
  {
    id: 'SYS_FAN4',
    label: 'F4',
    x: 288,
    y: 484,
    w: 16,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Unused spare chassis fan header (SYS_FAN4)',
  },
  {
    id: 'SYS_FAN5',
    label: 'F5',
    x: 306,
    y: 484,
    w: 16,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '4-pin PWM',
    rating: '1A / 12W Auto',
    connectsTo: 'Unused spare chassis fan header (SYS_FAN5)',
  },
  {
    id: 'JARGB_V2_2',
    label: 'ARGB2',
    x: 324,
    y: 484,
    w: 26,
    h: 18,
    layer: 'cooling',
    used: false,
    pins: '3-pin 5V ARGB (White)',
    rating: '5V Addressable RGB',
    connectsTo: 'Unused spare bottom-right 5V ARGB header (below JBAT1)',
  },
  {
    id: 'JOCFS1',
    label: 'OCFS',
    x: 352,
    y: 484,
    w: 18,
    h: 18,
    layer: 'front-panel',
    used: false,
    pins: '2-pin Safe Boot Jumper',
    rating: 'OC Safe Boot Jumper',
    connectsTo: 'Unused (left of JFP1)',
  },
  {
    id: 'JFP1',
    label: 'JFP1',
    x: 372,
    y: 484,
    w: 24,
    h: 18,
    layer: 'front-panel',
    used: true,
    pins: '9-pin Front Panel',
    rating: 'Power SW / Power LED',
    connectsTo: 'Fractal North Power SW (pins 6&8) + Power LED (pins 2&4)',
  },
];

export const WIRING_CONNECTIONS: WiringConnection[] = [
  {
    id: 'wire-atx24',
    label: '24-Pin Main ATX Power',
    shortLabel: '24-Pin ATX',
    layer: 'power',
    step: 5,
    from: { componentId: 'psu', port: 'Type 5 18+10-Pin MOTHERBOARD (Side)' },
    to: { componentId: 'motherboard', port: 'ATX_PWR1 (24-Pin)', headerId: 'ATX_PWR1' },
    cableType: 'Corsair Type 5 24-Pin ATX (18+10-pin PSU side, 610 mm)',
    boxCableNumber: 'PSU Box #1 of 7 — x1 ATX 24-pin',
    voltage: '+12V / +5V / +3.3V',
    criticality: 'critical',
    instructions:
      'Plug BOTH the 18-pin and 10-pin Type 5 ends into the RM750x SHIFT MOTHERBOARD sockets. Route up through the main rubber grommet to ATX_PWR1, support behind the board, and press until the clip clicks.',
    doNotDo: 'Do not leave the 10-pin PSU plug disconnected or the 24-pin plug half-seated; never use any non-Type 5 cable.',
    svgPoints: [
      [818, 534],
      [785, 534],
      [785, 264],
      [720, 264],
    ],
    points3d: [
      [-1.05, -1.55, -0.78],
      [-0.2, -1.55, -0.92],
      [0.62, -0.4, -0.92],
      [0.62, 0.35, -0.62],
    ],
  },
  {
    id: 'wire-eps1',
    label: 'CPU Power #1 (EPS12V 8-Pin → CPU_PWR1)',
    shortLabel: 'CPU_PWR1 (8-Pin)',
    layer: 'power',
    step: 5,
    from: { componentId: 'psu', port: 'Type 5 PCIe/CPU 8-Pin Port #4 (Rear-Most)' },
    to: { componentId: 'motherboard', port: 'CPU_PWR1 (Top-Left 8-Pin)', headerId: 'CPU_PWR1' },
    cableType: 'Corsair Type 5 EPS 4+4 Pin — Cable 1 of 2 (650 mm)',
    boxCableNumber: 'PSU Box #2 of 7 — x2 EPS/ATX12V 8-pin (4+4) [1/2]',
    partNumber: '34-000890',
    voltage: '+12V DC',
    criticality: 'critical',
    instructions:
      'Route the first EPS 8-pin CPU cable behind the far-rear motherboard tray up through the top-left cutout into CPU_PWR1 before mounting the CPU cooler.',
    doNotDo: 'NEVER force a PCIe 6+2 GPU cable (Box #4/#5, e.g. 34-000891) into CPU_PWR1; pin polarity is reversed.',
    svgPoints: [
      [818, 496],
      [756, 496],
      [756, 78],
      [443, 78],
      [443, 114],
    ],
    points3d: [
      [-1.59, -1.87, -0.794],
      [-1.59, -0.2, -0.98],
      [-1.59, 2.04, -0.98],
      [-1.06, 1.81, -0.535],
    ],
  },
  {
    id: 'wire-eps2',
    label: 'CPU Power #2 (EPS12V 8-Pin → CPU_PWR2)',
    shortLabel: 'CPU_PWR2 (8-Pin)',
    layer: 'power',
    step: 5,
    from: { componentId: 'psu', port: 'Type 5 PCIe/CPU 8-Pin Port #3 (Rear-Mid)' },
    to: { componentId: 'motherboard', port: 'CPU_PWR2 (Top-Left 8-Pin)', headerId: 'CPU_PWR2' },
    cableType: 'Corsair Type 5 EPS 4+4 Pin — Cable 2 of 2 (650 mm)',
    boxCableNumber: 'PSU Box #2 of 7 — x2 EPS/ATX12V 8-pin (4+4) [2/2]',
    partNumber: '34-000890',
    voltage: '+12V DC',
    criticality: 'critical',
    instructions:
      'Route the second identical EPS 8-pin CPU cable parallel to Cable #1 up through the top-left cutout into CPU_PWR2 for full dual-EPS VRM power delivery.',
    doNotDo: 'NEVER force a PCIe 6+2 GPU cable (Box #4/#5, e.g. 34-000891) into CPU_PWR2; pin polarity is reversed.',
    svgPoints: [
      [818, 514],
      [766, 514],
      [766, 66],
      [389, 66],
      [389, 114],
    ],
    points3d: [
      [-1.39, -1.87, -0.794],
      [-1.39, -0.2, -0.95],
      [-1.39, 1.98, -0.95],
      [-0.85, 1.81, -0.535],
    ],
  },
  {
    id: 'wire-pata-rear-fan',
    label: 'PATA 4-Pin Molex → KENOO Rear Exhaust Fan (Temp)',
    shortLabel: 'PATA Molex (Rear Fan)',
    layer: 'power',
    step: 5,
    from: { componentId: 'psu', port: 'Type 5 SATA/PATA 6-Pin Port #4 (Top Row)' },
    to: { componentId: 'rear-fan', port: '4-Pin Molex (KENOO 120mm Rear Exhaust)' },
    cableType: 'Corsair Type 5 PATA 4-Pin Molex (6-pin PSU side → 4× Molex)',
    boxCableNumber: 'PSU Box #7 of 7 — x1 PATA (4-pin)',
    voltage: '+12V DC (Fixed 100% Fan Speed)',
    criticality: 'standard',
    instructions:
      'Already plugged in from your current Fractal North setup: routes from the RM750x SHIFT top-row 6-pin SATA/PATA socket up the far-rear cable channel to the KENOO 120mm rear exhaust fan Molex lead.',
    doNotDo:
      'Do not force a Molex plug upside down (match the chamfered corners). Unplug and store Box #7 if you remove the KENOO fan later.',
    svgPoints: [
      [818, 586],
      [796, 586],
      [796, 672],
      [274, 672],
      [274, 590],
      [252, 590],
    ],
    points3d: [
      [-1.43, -1.61, -0.794],
      [-1.82, -1.61, -1.03],
      [-1.82, 1.92, -1.03],
      [-2.04, 1.62, -0.24],
    ],
  },
  {
    id: 'wire-gpu-12v2x6',
    label: 'Native 12V-2x6 GPU Power (16-Pin)',
    shortLabel: '12V-2x6 (16-Pin)',
    layer: 'power',
    step: 8,
    from: { componentId: 'psu', port: 'Type 5 PCIe/CPU Ports ×2 → 12V-2x6 (Side)' },
    to: { componentId: 'gpu', port: '16-Pin 12V-2x6 (RTX 5070 Ti)' },
    cableType: 'Corsair Type 5 12VHPWR / 12V-2x6 (12+4-pin → 2× Type-5 8-pin, 650 mm)',
    boxCableNumber: 'PSU Box #3 of 7 — x1 12VHPWR (12+4) pin',
    voltage: '+12V DC (up to 450W/600W)',
    criticality: 'critical',
    instructions:
      'Route cleanly through the PSU shroud cutout up to the RTX 5070 Ti. Push straight in until the retention clip clicks and zero gap remains. Keep 35 mm straight before bending.',
    doNotDo: 'Do NOT use the bulky 3×8-pin adapter when your RM750x SHIFT already has a native 12V-2x6 cable. Never leave it partially seated.',
    svgPoints: [
      [818, 560],
      [660, 560],
      [660, 396],
      [590, 396],
    ],
    points3d: [
      [-1.05, -1.62, -0.78],
      [0.25, -1.2, -0.7],
      [0.45, -0.58, 0.36],
      [0.25, -0.22, 0.42],
    ],
  },
  {
    id: 'wire-pcie-gpu',
    label: 'GPU to PCI_E1 (PCIe 5.0 x16)',
    shortLabel: 'PCI_E1 x16',
    layer: 'data',
    step: 8,
    from: { componentId: 'gpu', port: 'PCIe 5.0 x16 Edge Connector' },
    to: { componentId: 'motherboard', port: 'PCI_E1 (Armored Top Slot)' },
    cableType: 'Direct Motherboard Slot (Steel Armor)',
    voltage: '75W slot + PCIe 5.0 Data',
    criticality: 'standard',
    instructions:
      'First verify the MSI EZ PCIe Release button is in the LOCKED position (press to lock if unlocked). Remove PCIe slot covers 2 & 3 on the Fractal North rear, align the RTX 5070 Ti into top armored PCI_E1, and press evenly until seated.',
    doNotDo: 'Do not insert the GPU while EZ PCIe Release is unlocked, and do not use a lower chipset PCIe slot.',
    svgPoints: [
      [252, 396],
      [350, 396],
    ],
    points3d: [
      [-0.2, -0.32, 0.1],
      [-0.2, -0.32, -0.6],
    ],
  },
  {
    id: 'wire-m2-ssd',
    label: '970 EVO Plus 1TB → M2_1 Slot',
    shortLabel: 'M2_1 NVMe',
    layer: 'data',
    step: 2,
    from: { componentId: 'ssd', port: 'M.2 Key-M Edge (Primary)' },
    to: { componentId: 'motherboard', port: 'M2_1 (Direct CPU PCIe 5.0 x4)' },
    cableType: 'Direct M.2 2280 Slot (No Cable)',
    voltage: '3.3V via M.2',
    criticality: 'caution',
    instructions:
      'Release the tool-less EZ M.2 Shield Frozr heatsink on M2_1, peel the blue film off its thermal pad, insert the 970 EVO Plus at 30°, lock the EZ M.2 Clip II, and snap the heatsink back.',
    doNotDo: 'Do not forget to peel the thermal pad film, and avoid M2_2 (which shares lanes with rear USB4).',
    svgPoints: [
      [252, 316],
      [406, 316],
      [406, 360],
    ],
    points3d: [
      [-0.45, 0.04, -0.52],
      [-0.45, 0.04, -0.62],
    ],
  },
  {
    id: 'wire-m2-ssd2',
    label: 'Apacer AS2280P4 256GB → M2_4 Slot',
    shortLabel: 'M2_4 NVMe',
    layer: 'data',
    step: 2,
    from: { componentId: 'ssd2', port: 'M.2 Key-M Edge (Secondary)' },
    to: { componentId: 'motherboard', port: 'M2_4 (Chipset PCIe 4.0 x4)' },
    cableType: 'Direct M.2 2280 Slot (No Cable)',
    voltage: '3.3V via M.2',
    criticality: 'caution',
    instructions:
      'Remove the lower M.2 Shield Frozr cover, peel the film off the M2_4 thermal pad, insert the Apacer AS2280P4 at 30° into M2_4, lock the clip, and reattach the heatsink.',
    doNotDo: 'Skip M2_2 so rear USB4 stays at full speed; peel the thermal pad film before reinstalling the heatsink.',
    svgPoints: [
      [252, 356],
      [296, 356],
      [296, 506],
      [366, 506],
    ],
    points3d: [
      [-0.45, -0.82, -0.52],
      [-0.45, -0.82, -0.62],
    ],
  },
  {
    id: 'wire-cpu-fan',
    label: 'Phantom Spirit Dual Fans → CPU_FAN1',
    shortLabel: 'CPU_FAN1 (PWM)',
    layer: 'cooling',
    step: 3,
    from: { componentId: 'cooler', port: '2× TL-C12B-S V2 PWM (via Y-Splitter)' },
    to: { componentId: 'motherboard', port: 'CPU_FAN1 (4-Pin PWM)', headerId: 'CPU_FAN1' },
    cableType: 'Included Thermalright 4-Pin PWM Y-Splitter',
    voltage: '12V PWM (~0.40A total / 2A header max)',
    criticality: 'standard',
    instructions:
      'Plug both Phantom Spirit 120mm fan PWM leads into the included Y-splitter, then plug the single end into CPU_FAN1 at the top edge of the board.',
    doNotDo: 'Do not leave CPU_FAN1 empty or BIOS may halt with a CPU Fan Error warning.',
    svgPoints: [
      [252, 166],
      [593, 166],
      [593, 114],
    ],
    points3d: [
      [-0.3, 0.92, 0.15],
      [-0.1, 1.48, -0.35],
      [0.12, 1.56, -0.62],
    ],
  },
  {
    id: 'wire-cpu-argb',
    label: 'Phantom Spirit ARGB → JARGB_V2_3 (5V)',
    shortLabel: 'JARGB_V2_3 (5V)',
    layer: 'cooling',
    step: 7,
    from: { componentId: 'cooler', port: '2× 5V 3-Pin ARGB (Daisy-Chained)' },
    to: { componentId: 'motherboard', port: 'JARGB_V2_3 (Upper-Right Edge 5V 3-Pin)', headerId: 'JARGB_V2_3' },
    cableType: '3-Pin 5V Addressable RGB (5V - Data - Blank - GND)',
    voltage: '5V DC ONLY',
    criticality: 'critical',
    instructions:
      'Daisy-chain the two cooler fan 3-pin ARGB plugs together, then connect the open female 3-pin plug to JARGB_V2_3 on the upper-right edge (below SYS_FAN6, right above the EZ Debug LEDs & POST1 display).',
    doNotDo: 'NEVER plug into JRGB1 (4-pin 12V) at the bottom-left—12V will permanently fry 5V ARGB LEDs!',
    svgPoints: [
      [252, 200],
      [672, 200],
      [672, 178],
      [694, 178],
    ],
    points3d: [
      [-0.15, 0.85, 0.2],
      [0.35, 1.48, -0.35],
      [0.48, 1.56, -0.62],
    ],
  },
  {
    id: 'wire-front-fans',
    label: 'Fractal North 2× Aspect 14 → SYS_FAN1 & 2',
    shortLabel: 'SYS_FAN1 & 2',
    layer: 'cooling',
    step: 7,
    from: { componentId: 'fans', port: '2× Aspect 14 PWM Front Intake' },
    to: { componentId: 'motherboard', port: 'SYS_FAN1 (Top-Right) & SYS_FAN2 (Bottom)', headerId: 'SYS_FAN1' },
    cableType: '4-Pin PWM (individual or daisy-chained)',
    voltage: '12V PWM (~0.20A each / 1A header max)',
    criticality: 'standard',
    instructions:
      'Route the two pre-installed Aspect 14 PWM cables behind the tray: plug the upper fan into SYS_FAN1 (far top-right corner) and the lower fan into SYS_FAN2 (bottom edge), or daisy-chain both to SYS_FAN1.',
    doNotDo: 'Keep slack tucked behind the tray so cables cannot droop into GPU fans.',
    svgPoints: [
      [840, 340],
      [754, 340],
      [754, 88],
      [673, 88],
      [673, 114],
    ],
    points3d: [
      [1.72, 0.35, 0.0],
      [1.35, 0.1, -0.86],
      [0.72, -0.68, -0.86],
      [0.62, -0.68, -0.62],
    ],
  },
  {
    id: 'wire-usbc',
    label: 'Front USB-C → JUSBC1 (20Gbps)',
    shortLabel: 'Front USB-C',
    layer: 'front-panel',
    step: 6,
    from: { componentId: 'case', port: 'Front I/O USB-C Key-A Cable' },
    to: { componentId: 'motherboard', port: 'JUSBC1 (90° Type-E Header)', headerId: 'JUSBC1' },
    cableType: 'Internal USB 3.2 Key-A (Type-E)',
    voltage: '5V / up to 27W PD',
    criticality: 'standard',
    instructions:
      'Route the Fractal North front USB-C cable through the middle rubber grommet and press straight into the right-angled JUSBC1 below JAF_2.',
    doNotDo: 'Do not bend the rigid Type-E plug sideways against the PCB.',
    svgPoints: [
      [840, 146],
      [740, 146],
      [740, 362],
      [720, 362],
    ],
    points3d: [
      [1.55, 1.85, 0.05],
      [1.2, 0.9, -0.88],
      [0.74, -0.1, -0.88],
      [0.62, -0.1, -0.62],
    ],
  },
  {
    id: 'wire-usb3',
    label: 'Front USB 3.0 → JUSB3 (19-Pin)',
    shortLabel: 'Front USB 3.0',
    layer: 'front-panel',
    step: 6,
    from: { componentId: 'case', port: 'Front I/O USB 3.0 19-Pin Cable' },
    to: { componentId: 'motherboard', port: 'JUSB3 (90° USB 5Gbps)', headerId: 'JUSB3' },
    cableType: '19-Pin Internal USB 3.0 (Keyed)',
    voltage: '5V Data/Power',
    criticality: 'caution',
    instructions:
      'Align the raised bump on the Fractal North USB 3.0 plug with the cutout on the right-angled JUSB3 (below SATA1–4) and push straight in gently.',
    doNotDo: 'Never wiggle or force at an angle—19-pin USB 3.0 pins bend very easily.',
    svgPoints: [
      [840, 178],
      [748, 178],
      [748, 498],
      [720, 498],
    ],
    points3d: [
      [1.55, 1.85, -0.1],
      [1.25, 0.5, -0.9],
      [0.74, -0.35, -0.9],
      [0.62, -0.35, -0.62],
    ],
  },
  {
    id: 'wire-jfp1',
    label: 'Power Button & LED → JFP1',
    shortLabel: 'JFP1 Power SW',
    layer: 'front-panel',
    step: 6,
    from: { componentId: 'case', port: 'POWER SW & POWER LED Leads' },
    to: { componentId: 'motherboard', port: 'JFP1 (Bottom-Right)', headerId: 'JFP1' },
    cableType: 'Front Panel Pin Header (Pins 2/4 = LED, Pins 6/8 = Power SW)',
    voltage: '3.3V Logic Signal',
    criticality: 'caution',
    instructions:
      'On MSI JFP1 (missing pin at bottom-right #10): Top row left-to-right is PLED+ (2), PLED- (4), PWRSW (6 & 8). Power SW polarity does not matter; match + / - on Power LED.',
    doNotDo: 'Do not confuse JFP1 with JUSB1/2 headers nearby—read the silkscreen label "JFP1".',
    svgPoints: [
      [840, 210],
      [772, 210],
      [772, 658],
      [704, 658],
      [704, 610],
    ],
    points3d: [
      [1.55, 1.85, -0.25],
      [1.1, -0.8, -0.92],
      [0.45, -1.12, -0.88],
      [0.45, -1.12, -0.62],
    ],
  },
  {
    id: 'wire-jaud1',
    label: 'Front Audio & Mic → JAUD1',
    shortLabel: 'JAUD1 Audio',
    layer: 'front-panel',
    step: 6,
    from: { componentId: 'case', port: 'HD AUDIO Cable' },
    to: { componentId: 'motherboard', port: 'JAUD1 (Bottom-Left)', headerId: 'JAUD1' },
    cableType: '9-Pin Keyed HD Audio (Pin 8 blocked)',
    voltage: 'Analog Audio',
    criticality: 'standard',
    instructions:
      'Route along the bottom PSU shroud cutout to the bottom-left corner of the board and plug into JAUD1 (keyed by missing pin #8).',
    doNotDo: 'Do not plug into JRGB1 right next to it.',
    svgPoints: [
      [840, 242],
      [796, 242],
      [796, 686],
      [342, 686],
      [342, 610],
    ],
    points3d: [
      [1.55, 1.85, -0.35],
      [0.8, -1.25, -0.92],
      [-0.85, -1.18, -0.88],
      [-0.85, -1.12, -0.62],
    ],
  },
];

export const ASSEMBLY_STEPS: AssemblyStep[] = [
  {
    step: 1,
    title: 'Prep Workspace & Verify Case Standoffs',
    phase: 'Bench Prep',
    summary:
      'Place the MSI MAG X870E TOMAHAWK WIFI on its cardboard box (never on the outside of the anti-static bag). Open both side panels of the Fractal North and verify all 9 ATX standoffs match the board.',
    checklist: [
      'Touch bare unpainted metal on the case to discharge static (ESD).',
      'Remove the rear HDD tray inside the Fractal North PSU basement to give the 160 mm RM750x SHIFT clean clearance.',
      'Confirm all 9 ATX standoffs are installed in the Fractal North (no stray standoffs underneath).',
    ],
    safetyTip: 'A single misplaced standoff behind the motherboard PCB can short-circuit the board on first power-on.',
    relatedComponents: ['case', 'motherboard'],
    relatedWireIds: [],
  },
  {
    step: 2,
    title: 'Install Ryzen 7 9850X3D, DDR5 RAM & Both NVMe SSDs',
    phase: 'Bench Prep',
    summary:
      'Install CPU, RAM, and both M.2 NVMe SSDs while the motherboard is flat on its box—far easier than doing it inside the tower.',
    checklist: [
      'Lift the AM5 lever, align the Ryzen 7 9850X3D gold triangle to top-left, drop gently with zero force, and latch down (plastic cover pops off—keep it in the motherboard box for warranty/RMA).',
      'Insert the 2×16GB DDR5 sticks into DIMMA2 (slot 2) and DIMMB2 (slot 4) until the latch clicks.',
      'Remove M2_1 EZ Shield Frozr, peel the blue film off its thermal pad, install Samsung 970 EVO Plus 1TB in M2_1, lock EZ Clip II, and reattach heatsink.',
      'Remove the lower M.2 cover, peel the film off the M2_4 pad, install Apacer AS2280P4 256GB in M2_4 (skipping M2_2 to preserve USB4 lanes), and reattach cover.',
    ],
    safetyTip: 'Never touch AM5 socket pins and never forget to peel the thermal pad plastic film on both M2_1 and M2_4.',
    relatedComponents: ['cpu', 'ram', 'ssd', 'ssd2', 'motherboard'],
    relatedWireIds: ['wire-m2-ssd', 'wire-m2-ssd2'],
  },
  {
    step: 3,
    title: 'Mount Thermalright Phantom Spirit 120 SE ARGB',
    phase: 'Bench Prep',
    summary:
      'Install the AM5 mounting brackets, apply thermal paste, screw down the heatsink tower evenly, and attach both fans blowing toward the rear I/O.',
    checklist: [
      'PEEL THE CLEAR PLASTIC STICKER off the cooler copper base!',
      'Apply a pea-sized dot (or thin X) of thermal paste on the 9850X3D heatspreader.',
      'Alternate tightening the two spring screws a few turns at a time until snug.',
      'Orient both fans pushing air Front → Rear (open blade face toward front, plastic X-struts facing rear).',
      'Connect both cooler fans to the PWM Y-splitter → CPU_FAN1; clip front fan slightly higher (~9 mm) to clear 45 mm RGB RAM.',
    ],
    safetyTip: 'Leaving the plastic coldplate sticker on causes instant 95°C+ thermal throttling.',
    relatedComponents: ['cooler', 'cpu', 'ram'],
    relatedWireIds: ['wire-cpu-fan'],
  },
  {
    step: 4,
    title: 'Install Motherboard into Fractal North',
    phase: 'Chassis Install',
    summary:
      'The X870E Tomahawk has a pre-installed rear I/O shield. Lower the board carefully onto the 9 standoffs and secure with ATX screws.',
    checklist: [
      'Pre-route the two EPS 8-pin CPU cables through the top-left case cutout BEFORE screwing down the board (saves scraped knuckles!).',
      'Align the integrated rear I/O plate with the rear cutout and lower onto the center alignment standoff.',
      'Tighten all 9 motherboard screws snugly—do not over-torque.',
    ],
    safetyTip: 'Make sure no front-panel or fan cables are pinched underneath the motherboard.',
    relatedComponents: ['motherboard', 'case'],
    relatedWireIds: [],
  },
  {
    step: 5,
    title: 'Mount RM750x SHIFT PSU & Connect Core Power',
    phase: 'Power & Wiring',
    summary:
      'Slide the RM750x SHIFT into the basement with the fan facing DOWN and the Type 5 ports facing the right-side cable panel. Pre-plug your needed Type 5 cables first!',
    checklist: [
      'Plug 1× 24-pin ATX (18+10-pin), 2× 8-pin EPS (CPU), and 1× native 12V-2x6 (2× 8-pin PSU side) into the RM750x SHIFT side ports.',
      'Mount PSU with 4 rear screws (fan down over bottom dust filter).',
      'Connect ATX_PWR1 (24-pin) and CPU_PWR1 + CPU_PWR2 (dual 8-pin). Leave bottom PCIE_PWR1 empty—all 4× 8-pin PSU ports are full.',
    ],
    safetyTip: 'Use ONLY the Corsair Type 5 cables from the RM750x SHIFT box. Verify "CPU" labels on CPU_PWR1/2.',
    relatedComponents: ['psu', 'motherboard'],
    relatedWireIds: ['wire-atx24', 'wire-eps1', 'wire-eps2', 'wire-pata-rear-fan'],
  },
  {
    step: 6,
    title: 'Connect Fractal North Front Panel I/O',
    phase: 'Power & Wiring',
    summary:
      'Connect the case USB-C, USB 3.0, HD Audio, and Power Switch / LED leads along the right and bottom motherboard edges.',
    checklist: [
      'Front USB-C → JUSBC1 (right edge, below ATX_PWR1).',
      'Front USB 3.0 (19-pin) → JUSB3 (align notch carefully).',
      'HD AUDIO → JAUD1 (bottom-left corner).',
      'POWER SW (pins 6 & 8) + POWER LED (pins 2 & 4) → JFP1 (bottom-right).',
    ],
    safetyTip: 'Insert the 19-pin USB 3.0 plug straight in—bent pins are the #1 rookie front-panel mishap.',
    relatedComponents: ['case', 'motherboard'],
    relatedWireIds: ['wire-usbc', 'wire-usb3', 'wire-jfp1', 'wire-jaud1'],
  },
  {
    step: 7,
    title: 'Wire Front Intake Fans & 5V ARGB Lighting',
    phase: 'Power & Wiring',
    summary:
      'Connect the two pre-installed Aspect 14 PWM front fans directly to the motherboard and link the cooler ARGB to a 5V header.',
    checklist: [
      'Plug Fractal North Aspect 14 front fans into SYS_FAN1 and SYS_FAN2 (or use the PWM fan hub if included in your unit).',
      'Daisy-chain the Phantom Spirit 3-pin 5V ARGB leads and connect to JARGB_V2_3 (top-right, next to CPU_FAN1).',
      'Double-check JRGB1 (bottom-left 12V 4-pin) remains completely EMPTY.',
    ],
    safetyTip: '5V ARGB → 3-pin JARGB_V2 ONLY. Plugging into 12V JRGB1 will destroy the fan LEDs.',
    relatedComponents: ['fans', 'cooler', 'motherboard'],
    relatedWireIds: ['wire-front-fans', 'wire-cpu-argb'],
  },
  {
    step: 8,
    title: 'Install RTX 5070 Ti, Native 12V-2x6 & First-Boot Check',
    phase: 'Final Check',
    summary:
      'Install the GPU last so you have maximum room for wiring. Seat the native 12V-2x6 cable completely, install the GPU support bracket, and verify before flipping the PSU switch.',
    checklist: [
      'Ensure the MSI EZ PCIe Release button is in the LOCKED position before inserting the GPU (per MSI X870E manual).',
      'Remove PCIe slot covers 2 & 3, seat RTX 5070 Ti into top PCI_E1 until locked, and secure with 2 rear screws + MSI anti-sag bracket.',
      'Seat the native 12V-2x6 plug fully into the GPU (zero gap, clip locked, gentle bend ≥35 mm out).',
      'Gently curve RM750x SHIFT side cables, close the right panel without pinching, and plug DisplayPort/HDMI monitor cables into the RTX 5070 Ti (NOT motherboard rear I/O).',
      'Flip PSU switch to I, press Power, and wait 30–90s for first AM5 DDR5 memory training (yellow DRAM LED + EZ Digi-Debug code 15 is normal—do not cut power!).',
      'In BIOS: verify CPU idle temp (35–50 °C), 32 GB RAM, and both NVMe SSDs (970 EVO Plus + Apacer), then enable AMD EXPO Profile 1 (6000 MT/s).',
    ],
    safetyTip: 'Inspect the 12V-2x6 plug from both sides with a flashlight before powering on—zero visible gap!',
    relatedComponents: ['gpu', 'psu', 'case'],
    relatedWireIds: ['wire-pcie-gpu', 'wire-gpu-12v2x6'],
  },
];

export const CLEARANCE_CHECKS: ClearanceCheck[] = [
  {
    label: 'GPU Length (RTX 5070 Ti)',
    installedMm: 338,
    maxAllowedMm: 355,
    status: 'comfortable',
    note: '+17 mm clearance to front Aspect 14 fans (no front radiator).',
  },
  {
    label: 'CPU Cooler Height (Phantom Spirit 120 SE)',
    installedMm: 154,
    maxAllowedMm: 170,
    status: 'comfortable',
    note: '+16 mm margin to TG side panel (front fan raised ~9 mm for 45 mm RAM still leaves ~7 mm).',
  },
  {
    label: 'PSU Length (RM750x SHIFT)',
    installedMm: 160,
    maxAllowedMm: 255,
    status: 'comfortable',
    note: 'Fits easily with rear HDD cage removed/shifted forward.',
  },
  {
    label: 'Case Width for SHIFT Side Ports',
    installedMm: 210,
    maxAllowedMm: 215,
    status: 'snug',
    note: 'Fractal North is 215 mm wide vs Corsair 210 mm min (+5 mm margin—pre-bend Type 5 cables gently).',
  },
];

export const JFP1_PINOUT = [
  { pin: 2, row: 1, col: 1, label: 'PLED+', color: '#22c55e', note: 'Power LED +' },
  { pin: 4, row: 1, col: 2, label: 'PLED-', color: '#16a34a', note: 'Power LED -' },
  { pin: 6, row: 1, col: 3, label: 'PWR+', color: '#f59e0b', note: 'Power SW' },
  { pin: 8, row: 1, col: 4, label: 'PWR-', color: '#f59e0b', note: 'Power SW' },
  { pin: 10, row: 1, col: 5, label: 'NC', color: '#64748b', note: 'No Pin (Key)' },
  { pin: 1, row: 2, col: 1, label: 'HDD+', color: '#475569', note: 'Unused (North)' },
  { pin: 3, row: 2, col: 2, label: 'HDD-', color: '#475569', note: 'Unused (North)' },
  { pin: 5, row: 2, col: 3, label: 'RST-', color: '#475569', note: 'Unused (North)' },
  { pin: 7, row: 2, col: 4, label: 'RST+', color: '#475569', note: 'Unused (North)' },
  { pin: 9, row: 2, col: 5, label: 'RSVD', color: '#475569', note: 'Reserved' },
];

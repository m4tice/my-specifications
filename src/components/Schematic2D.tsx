import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Cable,
  ExternalLink,
  RotateCcw,
  ShieldAlert,
  ZoomIn,
  ZoomOut,
} from 'lucide-react';
import {
  ASSEMBLY_STEPS,
  COMPONENTS,
  ComponentId,
  JFP1_PINOUT,
  LAYER_META,
  MOBO_HEADERS,
  MotherboardHeader,
  WIRING_CONNECTIONS,
  WiringConnection,
  WiringLayer,
} from '../data/buildData';
import { ComponentPrice } from './ComponentPrice';

type Selection =
  | { kind: 'wire'; item: WiringConnection }
  | { kind: 'header'; item: MotherboardHeader }
  | { kind: 'component'; item: ComponentId };

const BOARD_X = 320;
const BOARD_Y = 108;
const BOARD_W = 400;
const BOARD_H = 508;

function pointsToPath(pts: [number, number][]): string {
  return pts.map(([x, y], i) => `${i === 0 ? 'M' : 'L'} ${x} ${y}`).join(' ');
}

export const Schematic2D: React.FC = () => {
  const [activeLayers, setActiveLayers] = useState<Record<WiringLayer, boolean>>({
    power: true,
    cooling: true,
    data: true,
    'front-panel': true,
  });
  const [stepFilter, setStepFilter] = useState<number | 'all'>('all');
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [dragging, setDragging] = useState<boolean>(false);
  const [dragOrigin, setDragOrigin] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [selection, setSelection] = useState<Selection>({
    kind: 'wire',
    item:
      WIRING_CONNECTIONS.find((w) => w.id === 'wire-gpu-12v2x6') ?? WIRING_CONNECTIONS[0],
  });

  const visibleWires = useMemo(() => {
    return WIRING_CONNECTIONS.filter((w) => {
      if (!activeLayers[w.layer]) return false;
      if (stepFilter !== 'all' && w.step !== stepFilter) return false;
      return true;
    });
  }, [activeLayers, stepFilter]);

  const toggleLayer = (layer: WiringLayer) => {
    setActiveLayers((prev) => ({ ...prev, [layer]: !prev[layer] }));
  };

  const handleResetView = () => {
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if ((e.target as HTMLElement).closest('[data-interactive="true"]')) return;
    setDragging(true);
    setDragOrigin({ x: e.clientX - pan.x, y: e.clientY - pan.y });
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!dragging) return;
    setPan({ x: e.clientX - dragOrigin.x, y: e.clientY - dragOrigin.y });
  };

  const handlePointerUp = () => setDragging(false);

  const selectedWireId = selection.kind === 'wire' ? selection.item.id : null;
  const selectedHeaderId =
    selection.kind === 'header'
      ? selection.item.id
      : selection.kind === 'wire'
        ? selection.item.to.headerId ?? null
        : null;

  return (
    <div className="workspace">
      <section className="stage-panel" aria-label="2D Interactive Wiring Schematic">
        <div className="stage-toolbar">
          <div className="toolbar-group">
            {(Object.keys(LAYER_META) as WiringLayer[]).map((layer) => {
              const meta = LAYER_META[layer];
              return (
                <button
                  key={layer}
                  type="button"
                  className={`chip ${activeLayers[layer] ? 'active' : ''}`}
                  onClick={() => toggleLayer(layer)}
                  title={meta.description}
                >
                  <span className="dot" style={{ backgroundColor: meta.color }} />
                  {meta.label}
                </button>
              );
            })}
          </div>

          <div className="toolbar-group">
            <label
              style={{
                fontSize: 12,
                color: 'var(--text-secondary)',
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              Step:
              <select
                value={stepFilter}
                onChange={(e) =>
                  setStepFilter(e.target.value === 'all' ? 'all' : Number(e.target.value))
                }
                style={{
                  background: 'var(--bg-panel)',
                  color: 'var(--text-primary)',
                  border: '1px solid var(--border)',
                  borderRadius: 6,
                  padding: '4px 8px',
                  fontSize: 12,
                }}
              >
                <option value="all">All Steps (1–8)</option>
                {ASSEMBLY_STEPS.map((s) => (
                  <option key={s.step} value={s.step}>
                    Step {s.step}: {s.title.slice(0, 28)}
                  </option>
                ))}
              </select>
            </label>

            <button
              type="button"
              className="icon-btn"
              onClick={() => setZoom((z) => Math.min(2, Number((z + 0.15).toFixed(2))))}
              aria-label="Zoom in"
            >
              <ZoomIn size={14} />
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={() => setZoom((z) => Math.max(0.65, Number((z - 0.15).toFixed(2))))}
              aria-label="Zoom out"
            >
              <ZoomOut size={14} />
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={handleResetView}
              aria-label="Reset view"
            >
              <RotateCcw size={14} />
            </button>
          </div>
        </div>

        <div className="blueprint-viewport">
          <svg
            viewBox="0 0 1120 740"
            width="100%"
            height="100%"
            style={{ cursor: dragging ? 'grabbing' : 'grab', display: 'block' }}
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerLeave={handlePointerUp}
          >
            <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
              {/* Title Block */}
              <text
                x={24}
                y={34}
                fill="var(--svg-text)"
                fontSize={16}
                fontWeight={700}
                fontFamily="var(--font-mono)"
              >
                SCHEMATIC // MSI MAG X870E TOMAHAWK WIFI + RM750x SHIFT + FRACTAL NORTH TG
              </text>
              <text
                x={24}
                y={54}
                fill="var(--svg-subtext)"
                fontSize={11.5}
                fontFamily="var(--font-mono)"
              >
                TARGET CPU: RYZEN 7 9850X3D (AM5) • RAM: 2×16GB DDR5 (DIMMA2/B2) • GPU: RTX 5070 Ti (NATIVE 12V-2x6)
              </text>

              {/* LEFT COLUMN: Cooler, SSD, GPU */}
              {/* Cooler Block */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'cooler' })}
              >
                <rect
                  x={24}
                  y={120}
                  width={228}
                  height={110}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'cooler'
                      ? '#06b6d4'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={38} y={145} fill="#06b6d4" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  CPU AIR COOLER
                </text>
                <text x={38} y={166} fill="var(--svg-text)" fontSize={13} fontWeight={700}>
                  Phantom Spirit 120 SE ARGB
                </text>
                <text x={38} y={185} fill="var(--svg-subtext)" fontSize={11}>
                  • 2× 4-pin PWM → Y-splitter → CPU_FAN1
                </text>
                <text x={38} y={203} fill="var(--svg-subtext)" fontSize={11}>
                  • 2× 5V 3-pin ARGB → JARGB_V2_3
                </text>
                <text x={38} y={220} fill="#ef4444" fontSize={10.5} fontWeight={700}>
                  ! Peel base sticker • 5V ARGB only
                </text>
              </g>

              {/* M.2 SSDs Block */}
              <g>
                <rect
                  x={24}
                  y={256}
                  width={228}
                  height={126}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' &&
                    (selection.item === 'ssd' || selection.item === 'ssd2')
                      ? '#c084fc'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={38} y={278} fill="#c084fc" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  NVME STORAGE (2× M.2 2280)
                </text>
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'ssd' })}
                >
                  <rect
                    x={34}
                    y={288}
                    width={208}
                    height={36}
                    rx={6}
                    fill={
                      selection.kind === 'component' && selection.item === 'ssd'
                        ? 'rgba(192, 132, 252, 0.22)'
                        : 'transparent'
                    }
                    stroke="#c084fc55"
                  />
                  <text x={42} y={304} fill="var(--svg-text)" fontSize={11.5} fontWeight={700}>
                    M2_1: Samsung 970 EVO Plus 1TB
                  </text>
                  <text x={42} y={318} fill="var(--svg-subtext)" fontSize={10}>
                    CPU direct PCIe 5.0 x4 (OS/Primary)
                  </text>
                </g>
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'ssd2' })}
                >
                  <rect
                    x={34}
                    y={330}
                    width={208}
                    height={36}
                    rx={6}
                    fill={
                      selection.kind === 'component' && selection.item === 'ssd2'
                        ? 'rgba(168, 85, 247, 0.22)'
                        : 'transparent'
                    }
                    stroke="#a855f755"
                  />
                  <text x={42} y={346} fill="var(--svg-text)" fontSize={11.5} fontWeight={700}>
                    M2_4: Apacer AS2280P4 256GB
                  </text>
                  <text x={42} y={360} fill="var(--svg-subtext)" fontSize={10}>
                    Chipset PCIe 4.0 x4 (skips M2_2 USB4)
                  </text>
                </g>
                <text x={38} y={376} fill="#f59e0b" fontSize={9.8} fontWeight={600}>
                  ! Peel protective film off both M.2 thermal pads
                </text>
              </g>

              {/* GPU Block */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'gpu' })}
              >
                <rect
                  x={24}
                  y={400}
                  width={228}
                  height={138}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'gpu'
                      ? '#84cc16'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={38} y={424} fill="#84cc16" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  GRAPHICS CARD (300W TDP)
                </text>
                <text x={38} y={445} fill="var(--svg-text)" fontSize={13} fontWeight={700}>
                  MSI RTX 5070 Ti GAMING TRIO
                </text>
                <text x={38} y={465} fill="var(--svg-subtext)" fontSize={11}>
                  • Slot: Top armored PCI_E1 (PCIe 5.0 x16)
                </text>
                <text x={38} y={483} fill="var(--svg-subtext)" fontSize={11}>
                  • Power: Native 16-pin 12V-2x6 cable
                </text>
                <text x={38} y={501} fill="var(--svg-subtext)" fontSize={11}>
                  • Length: 338mm / 355mm max (+17mm)
                </text>
                <text x={38} y={522} fill="#ef4444" fontSize={10.5} fontWeight={700}>
                  ! Seat 12V-2x6 fully (ZERO gap) + anti-sag
                </text>
              </g>

              {/* Temporary KENOO 120mm Rear Exhaust Fan */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'rear-fan' })}
              >
                <rect
                  x={24}
                  y={550}
                  width={228}
                  height={80}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'rear-fan'
                      ? '#f59e0b'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={38} y={572} fill="#f59e0b" fontSize={10.5} fontWeight={700} fontFamily="var(--font-mono)">
                  REAR EXHAUST (TEMP REUSE)
                </text>
                <text x={38} y={592} fill="var(--svg-text)" fontSize={12.5} fontWeight={700}>
                  KENOO 120mm Molex Fan
                </text>
                <text x={38} y={612} fill="var(--svg-subtext)" fontSize={10.5}>
                  • 4-pin Molex → PSU Box #7 PATA
                </text>
              </g>

              {/* CENTER: MSI MAG X870E TOMAHAWK WIFI PCB */}
              <g>
                <rect
                  x={BOARD_X}
                  y={BOARD_Y}
                  width={BOARD_W}
                  height={BOARD_H}
                  rx={14}
                  fill="var(--svg-pcb)"
                  stroke="var(--svg-pcb-stroke)"
                  strokeWidth={2.5}
                />
                {/* Left Rear I/O + Two-Tier VRM Heatsink */}
                <rect
                  x={BOARD_X + 10}
                  y={BOARD_Y + 34}
                  width={56}
                  height={186}
                  rx={6}
                  fill="var(--svg-block)"
                  stroke="var(--svg-block-stroke)"
                />
                <rect
                  x={BOARD_X + 16}
                  y={BOARD_Y + 46}
                  width={44}
                  height={16}
                  rx={3}
                  fill="rgba(132, 204, 22, 0.16)"
                  stroke="#84cc16"
                  strokeWidth={1}
                />
                <text
                  x={BOARD_X + 38}
                  y={BOARD_Y + 58}
                  fill="#84cc16"
                  fontSize={9}
                  fontWeight={700}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  MAG
                </text>
                <text
                  x={BOARD_X + 38}
                  y={BOARD_Y + 140}
                  fill="var(--svg-subtext)"
                  fontSize={9.5}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                  transform={`rotate(-90 ${BOARD_X + 38} ${BOARD_Y + 140})`}
                >
                  REAR I/O + VRM HEATSINK
                </text>

                {/* Top Extended VRM Heatsink (MAG) */}
                <rect
                  x={BOARD_X + 156}
                  y={BOARD_Y + 8}
                  width={90}
                  height={32}
                  rx={5}
                  fill="var(--svg-block)"
                  stroke="var(--svg-block-stroke)"
                />
                <text
                  x={BOARD_X + 201}
                  y={BOARD_Y + 28}
                  fill="#84cc16"
                  fontSize={10}
                  fontWeight={700}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  MAG VRM
                </text>

                {/* EZ Digi-Debug '88' LED Display (POST1 — upper-right below JARGB_V2_3, above ATX_PWR1) */}
                <rect
                  x={BOARD_X + 373}
                  y={BOARD_Y + 88}
                  width={24}
                  height={20}
                  rx={3}
                  fill="#0f172a"
                  stroke="#94a3b8"
                  strokeWidth={1}
                />
                <text
                  x={BOARD_X + 385}
                  y={BOARD_Y + 102}
                  fill="#f8fafc"
                  fontSize={10.5}
                  fontWeight={700}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  88
                </text>

                {/* MSI EZ PCIe Release Push-Button */}
                <rect
                  x={BOARD_X + 344}
                  y={BOARD_Y + 214}
                  width={22}
                  height={22}
                  rx={4}
                  fill="var(--svg-block)"
                  stroke="#84cc16"
                  strokeWidth={1.2}
                />
                <circle cx={BOARD_X + 355} cy={BOARD_Y + 225} r={5.5} fill="#84cc16" opacity={0.75} />

                {/* CPU Socket AM5 */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'cpu' })}
                >
                  <rect
                    x={BOARD_X + 106}
                    y={BOARD_Y + 80}
                    width={114}
                    height={114}
                    rx={8}
                    fill="rgba(249, 115, 22, 0.14)"
                    stroke="#f97316"
                    strokeWidth={2}
                  />
                  {/* Gold triangle indicator */}
                  <polygon
                    points={`${BOARD_X + 112},${BOARD_Y + 86} ${BOARD_X + 126},${BOARD_Y + 86} ${BOARD_X + 112},${BOARD_Y + 100}`}
                    fill="#facc15"
                  />
                  <text
                    x={BOARD_X + 163}
                    y={BOARD_Y + 131}
                    fill="var(--svg-text)"
                    fontSize={12}
                    fontWeight={700}
                    textAnchor="middle"
                  >
                    SOCKET AM5
                  </text>
                  <text
                    x={BOARD_X + 163}
                    y={BOARD_Y + 149}
                    fill="#f97316"
                    fontSize={11}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    Ryzen 7 9850X3D
                  </text>
                  <text
                    x={BOARD_X + 163}
                    y={BOARD_Y + 167}
                    fill="var(--svg-subtext)"
                    fontSize={9.5}
                    textAnchor="middle"
                  >
                    ▲ Align gold triangle
                  </text>
                </g>

                {/* 4x DDR5 DIMM Slots */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'ram' })}
                >
                  {['A1', 'A2', 'B1', 'B2'].map((slot, idx) => {
                    const active = slot === 'A2' || slot === 'B2';
                    const sx = BOARD_X + 246 + idx * 24;
                    return (
                      <g key={slot}>
                        <rect
                          x={sx}
                          y={BOARD_Y + 56}
                          width={16}
                          height={152}
                          rx={3}
                          fill={active ? 'rgba(56, 189, 248, 0.28)' : 'var(--svg-block)'}
                          stroke={active ? '#38bdf8' : 'var(--svg-block-stroke)'}
                          strokeWidth={active ? 2 : 1}
                        />
                        <text
                          x={sx + 8}
                          y={BOARD_Y + 221}
                          fill={active ? '#38bdf8' : 'var(--svg-subtext)'}
                          fontSize={9.5}
                          fontWeight={active ? 700 : 500}
                          fontFamily="var(--font-mono)"
                          textAnchor="middle"
                        >
                          {slot}
                        </text>
                      </g>
                    );
                  })}
                  <text
                    x={BOARD_X + 290}
                    y={BOARD_Y + 48}
                    fill="#38bdf8"
                    fontSize={9}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    USE A2 + B2
                  </text>
                </g>

                {/* 1. M2_1 EZ Shield Frozr II (01. TOMAHAWK) */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'ssd' })}
                >
                  <rect
                    x={BOARD_X + 34}
                    y={BOARD_Y + 238}
                    width={226}
                    height={28}
                    rx={5}
                    fill="rgba(192, 132, 252, 0.2)"
                    stroke="#c084fc"
                    strokeWidth={1.8}
                  />
                  <text
                    x={BOARD_X + 147}
                    y={BOARD_Y + 256}
                    fill="var(--svg-text)"
                    fontSize={10}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    01. M2_1 • 970 EVO Plus (CPU Direct)
                  </text>
                </g>

                {/* 2. PCI_E1 Armored PCIe 5.0 x16 Slot */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'gpu' })}
                >
                  <rect
                    x={BOARD_X + 30}
                    y={BOARD_Y + 274}
                    width={234}
                    height={28}
                    rx={4}
                    fill="rgba(132, 204, 22, 0.2)"
                    stroke="#84cc16"
                    strokeWidth={2}
                  />
                  <text
                    x={BOARD_X + 147}
                    y={BOARD_Y + 292}
                    fill="var(--svg-text)"
                    fontSize={10}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    PCI_E1 • Steel Armor PCIe 5.0 x16 (GPU)
                  </text>
                </g>

                {/* Tall 3-Section X870E Chipset Heatsink */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'motherboard' })}
                >
                  <rect
                    x={BOARD_X + 258}
                    y={BOARD_Y + 312}
                    width={106}
                    height={132}
                    rx={8}
                    fill="var(--svg-block)"
                    stroke="var(--svg-block-stroke)"
                  />
                  <text
                    x={BOARD_X + 311}
                    y={BOARD_Y + 362}
                    fill="var(--svg-text)"
                    fontSize={11}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    MAG X870E
                  </text>
                  <text
                    x={BOARD_X + 311}
                    y={BOARD_Y + 380}
                    fill="#84cc16"
                    fontSize={9.8}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    TOMAHAWK WIFI
                  </text>
                  <text
                    x={BOARD_X + 311}
                    y={BOARD_Y + 398}
                    fill="var(--svg-subtext)"
                    fontSize={8.8}
                    textAnchor="middle"
                  >
                    ATX 305 × 244 mm
                  </text>
                </g>

                {/* 3. M2_2 + M2_3 Double-Height Shield Frozr (02. / 03.) */}
                <rect
                  x={BOARD_X + 42}
                  y={BOARD_Y + 312}
                  width={202}
                  height={34}
                  rx={4}
                  fill="var(--svg-block)"
                  stroke="var(--svg-block-stroke)"
                  strokeDasharray="4 3"
                />
                <text
                  x={BOARD_X + 143}
                  y={BOARD_Y + 333}
                  fill="var(--svg-subtext)"
                  fontSize={8.8}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  02./03. M2_2 &amp; M2_3 (Unused — skips USB4)
                </text>

                {/* 4. PCI_E2 Full-Length Slot (PCIe 3.0 x1) */}
                <rect
                  x={BOARD_X + 30}
                  y={BOARD_Y + 354}
                  width={214}
                  height={20}
                  rx={3}
                  fill="var(--svg-block)"
                  stroke="var(--svg-block-stroke)"
                />
                <text
                  x={BOARD_X + 137}
                  y={BOARD_Y + 368}
                  fill="var(--svg-subtext)"
                  fontSize={8.6}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  PCI_E2 • PCIe 3.0 x1 (Full-Length)
                </text>

                {/* 5. M2_4 Shield Frozr (04. — Apacer AS2280P4 256GB) */}
                <g
                  data-interactive="true"
                  style={{ cursor: 'pointer' }}
                  onClick={() => setSelection({ kind: 'component', item: 'ssd2' })}
                >
                  <rect
                    x={BOARD_X + 42}
                    y={BOARD_Y + 382}
                    width={202}
                    height={28}
                    rx={5}
                    fill="rgba(168, 85, 247, 0.2)"
                    stroke="#a855f7"
                    strokeWidth={1.8}
                  />
                  <text
                    x={BOARD_X + 143}
                    y={BOARD_Y + 400}
                    fill="var(--svg-text)"
                    fontSize={9.6}
                    fontWeight={700}
                    fontFamily="var(--font-mono)"
                    textAnchor="middle"
                  >
                    04. M2_4 • Apacer AS2280P4 256GB
                  </text>
                </g>

                {/* 6. PCI_E3 Full-Length Slot (PCIe 4.0 x4) */}
                <rect
                  x={BOARD_X + 30}
                  y={BOARD_Y + 418}
                  width={214}
                  height={20}
                  rx={3}
                  fill="var(--svg-block)"
                  stroke="var(--svg-block-stroke)"
                />
                <text
                  x={BOARD_X + 137}
                  y={BOARD_Y + 432}
                  fill="var(--svg-subtext)"
                  fontSize={8.6}
                  fontFamily="var(--font-mono)"
                  textAnchor="middle"
                >
                  PCI_E3 • PCIe 4.0 x4 (Full-Length)
                </text>

                {/* Clickable Motherboard Headers */}
                {MOBO_HEADERS.map((hdr) => {
                  const isWarning = hdr.layer === 'warning';
                  const isUnused = !hdr.used;
                  const activeColor =
                    hdr.layer === 'warning' ? '#ef4444' : LAYER_META[hdr.layer].color;
                  const color = isUnused ? '#64748b' : activeColor;
                  const isSelected = selectedHeaderId === hdr.id;
                  const hx = BOARD_X + hdr.x;
                  const hy = BOARD_Y + hdr.y;
                  const isVertical = hdr.h > hdr.w;
                  const fontSize = isVertical
                    ? 7.8
                    : hdr.h <= 14
                      ? 6.4
                      : hdr.w <= 20
                        ? 6.6
                        : hdr.w <= 28
                          ? 7.2
                          : 8.4;
                  return (
                    <g
                      key={hdr.id}
                      data-interactive="true"
                      style={{ cursor: 'pointer' }}
                      onClick={() => setSelection({ kind: 'header', item: hdr })}
                    >
                      <rect
                        x={hx}
                        y={hy}
                        width={hdr.w}
                        height={hdr.h}
                        rx={3.5}
                        fill={
                          isSelected
                            ? isUnused
                              ? '#475569'
                              : color
                            : isUnused
                              ? 'rgba(100, 116, 139, 0.14)'
                              : `${color}28`
                        }
                        stroke={isSelected && isWarning ? '#ef4444' : color}
                        strokeWidth={isSelected ? 2.2 : isUnused ? 1 : 1.5}
                        strokeDasharray={isWarning ? '3 2' : undefined}
                        opacity={isUnused && !isSelected ? 0.72 : 1}
                      />
                      <text
                        x={hx + hdr.w / 2}
                        y={hy + hdr.h / 2 + (fontSize * 0.36)}
                        fill={
                          isSelected
                            ? '#ffffff'
                            : isUnused
                              ? 'var(--svg-subtext)'
                              : 'var(--svg-text)'
                        }
                        fontSize={fontSize}
                        fontWeight={isUnused ? 600 : 700}
                        fontFamily="var(--font-mono)"
                        textAnchor="middle"
                        transform={
                          isVertical
                            ? `rotate(-90 ${hx + hdr.w / 2} ${hy + hdr.h / 2})`
                            : undefined
                        }
                      >
                        {hdr.label}
                      </text>
                    </g>
                  );
                })}
              </g>

              {/* RIGHT COLUMN: Fractal North Front I/O, Aspect 14 Fans, RM750x SHIFT */}
              {/* Fractal North Front I/O */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'case' })}
              >
                <rect
                  x={840}
                  y={108}
                  width={254}
                  height={162}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'case'
                      ? '#f59e0b'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={854} y={132} fill="#f59e0b" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  FRACTAL NORTH FRONT I/O
                </text>
                <text x={854} y={152} fill="var(--svg-text)" fontSize={11.5}>
                  • USB-C Type-E → JUSBC1
                </text>
                <text x={854} y={182} fill="var(--svg-text)" fontSize={11.5}>
                  • USB 3.0 (19-pin) → JUSB3
                </text>
                <text x={854} y={214} fill="var(--svg-text)" fontSize={11.5}>
                  • Power SW &amp; LED → JFP1
                </text>
                <text x={854} y={246} fill="var(--svg-text)" fontSize={11.5}>
                  • HD Audio / Mic → JAUD1
                </text>
              </g>

              {/* 2x Aspect 14 PWM Front Intake Fans */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'fans' })}
              >
                <rect
                  x={840}
                  y={298}
                  width={254}
                  height={110}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'fans'
                      ? '#14b8a6'
                      : 'var(--svg-block-stroke)'
                  }
                  strokeWidth={2}
                />
                <text x={854} y={322} fill="#14b8a6" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  PRE-INSTALLED FRONT FANS
                </text>
                <text x={854} y={343} fill="var(--svg-text)" fontSize={13} fontWeight={700}>
                  2× Fractal Aspect 14 PWM
                </text>
                <text x={854} y={363} fill="var(--svg-subtext)" fontSize={11}>
                  Connect directly to SYS_FAN1 &amp; SYS_FAN2
                </text>
                <text x={854} y={380} fill="var(--svg-subtext)" fontSize={11}>
                  (or use PWM hub if included in your box).
                </text>
              </g>

              {/* Corsair RM750x SHIFT PSU */}
              <g
                data-interactive="true"
                style={{ cursor: 'pointer' }}
                onClick={() => setSelection({ kind: 'component', item: 'psu' })}
              >
                <rect
                  x={818}
                  y={440}
                  width={276}
                  height={208}
                  rx={10}
                  fill="var(--svg-block)"
                  stroke={
                    selection.kind === 'component' && selection.item === 'psu'
                      ? '#ef4444'
                      : '#ef444488'
                  }
                  strokeWidth={2}
                />
                <text x={832} y={464} fill="#ef4444" fontSize={11} fontWeight={700} fontFamily="var(--font-mono)">
                  PSU // SIDE-MOUNTED TYPE 5 PORTS
                </text>
                <text x={832} y={484} fill="var(--svg-text)" fontSize={13} fontWeight={700}>
                  Corsair RM750x SHIFT (750W)
                </text>
                <text x={832} y={506} fill="var(--svg-subtext)" fontSize={10.5}>
                  [Box #2] 2× EPS 8-pin (34-000890) → CPU_PWR1 &amp; 2
                </text>
                <text x={832} y={534} fill="var(--svg-subtext)" fontSize={10.5}>
                  [Box #1] ATX 24-pin (18+10-pin) → ATX_PWR1
                </text>
                <text x={832} y={562} fill="var(--svg-subtext)" fontSize={10.5}>
                  [Box #3] 12VHPWR (2× 8-pin) → RTX 5070 Ti
                </text>
                <text x={832} y={588} fill="var(--svg-subtext)" fontSize={10.5}>
                  [Box #7] PATA 4-pin Molex → KENOO Rear Fan
                </text>
                <text x={832} y={614} fill="#f59e0b" fontSize={10.5} fontWeight={700}>
                  ! Type 5 Micro-Fit ONLY • Fan facing DOWN
                </text>
                <text x={832} y={632} fill="var(--svg-subtext)" fontSize={10}>
                  5 Cables Used • CP-9020251-NA • 160mm length
                </text>
              </g>

              {/* WIRING PATHS */}
              {visibleWires.map((wire) => {
                const color = LAYER_META[wire.layer].color;
                const isSelected = selectedWireId === wire.id;
                const d = pointsToPath(wire.svgPoints);
                return (
                  <g
                    key={wire.id}
                    data-interactive="true"
                    style={{ cursor: 'pointer' }}
                    onClick={() => setSelection({ kind: 'wire', item: wire })}
                  >
                    {/* Wide invisible hit target */}
                    <path d={d} fill="none" stroke="transparent" strokeWidth={14} />
                    {/* Glow halo when selected */}
                    {isSelected && (
                      <path
                        d={d}
                        fill="none"
                        stroke={color}
                        strokeWidth={7}
                        strokeOpacity={0.28}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    )}
                    <path
                      d={d}
                      fill="none"
                      stroke={color}
                      strokeWidth={isSelected ? 3.5 : 2.1}
                      strokeDasharray={wire.criticality === 'critical' ? undefined : '7 4'}
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      opacity={selectedWireId && !isSelected ? 0.35 : 0.95}
                    />
                    {/* Endpoints */}
                    <circle
                      cx={wire.svgPoints[0][0]}
                      cy={wire.svgPoints[0][1]}
                      r={isSelected ? 5 : 3.5}
                      fill={color}
                    />
                    <circle
                      cx={wire.svgPoints[wire.svgPoints.length - 1][0]}
                      cy={wire.svgPoints[wire.svgPoints.length - 1][1]}
                      r={isSelected ? 5 : 3.5}
                      fill={color}
                    />
                  </g>
                );
              })}
            </g>
          </svg>

          <div className="viewport-hint">
            Drag to pan • Click any cable, motherboard header, or component block to inspect pinouts &amp; safety rules
          </div>
        </div>
      </section>

      {/* RIGHT INSPECTOR PANEL */}
      <aside className="inspector-panel">
        <div className="card">
          {selection.kind === 'wire' && (
            <>
              <div className="card-header">
                <div>
                  <h2 className="card-title">{selection.item.label}</h2>
                  <p className="card-subtitle">
                    Step {selection.item.step} • {LAYER_META[selection.item.layer].label}
                  </p>
                </div>
                <span className={`badge ${selection.item.criticality}`}>
                  {selection.item.criticality.toUpperCase()}
                </span>
              </div>

              <div className="kv-list">
                <div className="kv-row">
                  <span className="kv-label">From</span>
                  <span className="kv-value">{selection.item.from.port}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">To</span>
                  <span className="kv-value">{selection.item.to.port}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">Cable</span>
                  <span className="kv-value">{selection.item.cableType}</span>
                </div>
                {selection.item.boxCableNumber && (
                  <div className="kv-row">
                    <span className="kv-label">Box Cable #</span>
                    <span className="kv-value">{selection.item.boxCableNumber}</span>
                  </div>
                )}
                {selection.item.partNumber && (
                  <div className="kv-row">
                    <span className="kv-label">Part Number</span>
                    <span className="kv-value" style={{ fontFamily: 'var(--font-mono)' }}>
                      {selection.item.partNumber}
                    </span>
                  </div>
                )}
                <div className="kv-row">
                  <span className="kv-label">Voltage / Rail</span>
                  <span className="kv-value">{selection.item.voltage}</span>
                </div>
              </div>

              <div className="callout info">
                <Cable size={16} />
                <div>
                  <strong>How to connect:</strong> {selection.item.instructions}
                </div>
              </div>

              <div className="callout danger">
                <ShieldAlert size={16} />
                <div>
                  <strong>Do NOT:</strong> {selection.item.doNotDo}
                </div>
              </div>

              {selection.item.id === 'wire-jfp1' && (
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>
                    MSI JFP1 Pin Map (Top row = even, Bottom = odd)
                  </div>
                  <div className="jfp1-grid">
                    {JFP1_PINOUT.map((p) => (
                      <div
                        key={p.pin}
                        className="jfp1-pin"
                        style={{ borderColor: p.color }}
                        title={p.note}
                      >
                        <span style={{ color: 'var(--text-muted)' }}>#{p.pin}</span>
                        <strong style={{ color: p.color }}>{p.label}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {selection.kind === 'header' && (
            <>
              <div className="card-header">
                <div>
                  <h2 className="card-title">{selection.item.label}</h2>
                  <p className="card-subtitle">MSI MAG X870E TOMAHAWK WIFI Header</p>
                </div>
                <span
                  className={`badge ${
                    selection.item.layer === 'warning' ? 'critical' : 'standard'
                  }`}
                >
                  {selection.item.pins}
                </span>
              </div>

              <div className="kv-list">
                <div className="kv-row">
                  <span className="kv-label">Electrical Rating</span>
                  <span className="kv-value">{selection.item.rating}</span>
                </div>
                <div className="kv-row">
                  <span className="kv-label">Connects To</span>
                  <span className="kv-value">{selection.item.connectsTo}</span>
                </div>
              </div>

              {selection.item.warning && (
                <div className="callout danger">
                  <AlertTriangle size={16} />
                  <div>{selection.item.warning}</div>
                </div>
              )}

              {selection.item.id === 'JFP1' && (
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>
                    JFP1 Pinout (Fractal North uses PLED &amp; Power SW)
                  </div>
                  <div className="jfp1-grid">
                    {JFP1_PINOUT.map((p) => (
                      <div key={p.pin} className="jfp1-pin" style={{ borderColor: p.color }}>
                        <span style={{ color: 'var(--text-muted)' }}>#{p.pin}</span>
                        <strong style={{ color: p.color }}>{p.label}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}

          {selection.kind === 'component' && (() => {
            const comp = COMPONENTS[selection.item];
            return (
              <>
                <div className="card-header">
                  <div>
                    <h2 className="card-title">{comp.name}</h2>
                    <p className="card-subtitle">{comp.category}</p>
                  </div>
                  <span className="badge standard">{comp.powerDraw}</span>
                </div>

                <ComponentPrice pricing={comp.pricing} variant="card" />

                {comp.statusNote && (
                  <div className="callout warning" style={{ marginTop: 0, marginBottom: 10 }}>
                    <AlertTriangle size={15} />
                    <div>{comp.statusNote}</div>
                  </div>
                )}

                <div className="kv-list">
                  <div className="kv-row">
                    <span className="kv-label">Dimensions</span>
                    <span className="kv-value">{comp.dimensionsMm}</span>
                  </div>
                  {comp.keySpecs.map((kv) => (
                    <div key={kv.label} className="kv-row">
                      <span className="kv-label">{kv.label}</span>
                      <span className="kv-value">{kv.value}</span>
                    </div>
                  ))}
                </div>

                {comp.safetyNotes.length > 0 && (
                  <div className="callout danger">
                    <ShieldAlert size={16} />
                    <div>
                      <strong>Safety notes:</strong>
                      <ul style={{ margin: '4px 0 0', paddingLeft: 16 }}>
                        {comp.safetyNotes.map((n) => (
                          <li key={n}>{n}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}

                <div style={{ marginTop: 12, fontSize: 12 }}>
                  <a href={comp.manualUrl} target="_blank" rel="noreferrer">
                    {comp.manualLabel} <ExternalLink size={12} style={{ verticalAlign: 'middle' }} />
                  </a>
                </div>
              </>
            );
          })()}
        </div>

        {/* Cable Index */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: 8 }}>
            <div>
              <h3 className="card-title">All Connections ({visibleWires.length})</h3>
              <p className="card-subtitle">Click a cable to highlight its path</p>
            </div>
          </div>
          <div className="wire-list">
            {visibleWires.map((w) => (
              <button
                key={w.id}
                type="button"
                className={`wire-item-btn ${selectedWireId === w.id ? 'selected' : ''}`}
                onClick={() => setSelection({ kind: 'wire', item: w })}
              >
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                  <span className="dot" style={{ backgroundColor: LAYER_META[w.layer].color }} />
                  <span>{w.label}</span>
                </span>
                <span style={{ fontSize: 11, color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  S{w.step}
                </span>
              </button>
            ))}
          </div>
        </div>
      </aside>
    </div>
  );
};
